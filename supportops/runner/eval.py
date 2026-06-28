import json
import shutil
import time
from datetime import datetime
from pathlib import Path
from typing import TypeGuard

from supportops.config import settings
from supportops.domain.store import diff_world, save_world
from supportops.provenance import base_run_provenance, episode_hash_payload, suite_manifest_hash
from supportops.reports.generate import generate_report
from supportops.runner.policy_graph import analyze_policy_graph
from supportops.runner.recovery import analyze_recovery
from supportops.runner.agents.browser import ReactBrowserAgent, ReactBrowserUnguidedAgent
from supportops.runner.agents.browser_smoke import ScriptedBrowserSmokeAgent
from supportops.runner.agents.null import NullAgent
from supportops.runner.agents.oracle import ScriptedOracleAgent
from supportops.runner.agents.tool_oracle import ToolOracleAgent
from supportops.runner.schema import Agent, EpisodeMetrics, EpisodeResult, app_surface_from_url
from supportops.seeds.base import build_world
from supportops.tasks.loader import get_task, list_tasks
from supportops.tasks.schema import AppSurface
from supportops.traces.writer import TraceWriter
from supportops.verifiers.registry import get_verifier
from supportops.verifiers.schema import FAILURE_TAGS, VerifierResult, summarize_checks
from supportops.verifiers.temporal import temporal_checks


AGENTS: dict[str, type[Agent]] = {
    "null": NullAgent,
    "oracle": ScriptedOracleAgent,
    "oracle-tool": ToolOracleAgent,
    "react-browser": ReactBrowserAgent,
    "react-browser-unguided": ReactBrowserUnguidedAgent,
    "scripted-browser": ScriptedBrowserSmokeAgent,
}

BROWSER_PROCESS_AGENT_NAMES = {"react-browser", "react-browser-unguided", "scripted-browser"}


def known_agents() -> list[str]:
    return sorted(AGENTS)


def validate_agent_name(agent_name: str) -> None:
    if agent_name not in AGENTS:
        raise ValueError(f"Unknown agent: {agent_name}. Known agents: {', '.join(known_agents())}")


def run_one(
    task_id: str,
    agent_name: str,
    run_root: Path | None = None,
    *,
    write_report_artifacts: bool = True,
    suite_manifest_hash: str | None = None,
) -> EpisodeResult:
    validate_agent_name(agent_name)
    task = get_task(task_id)
    created_run = run_root is None
    run_root = run_root or new_run_dir()
    run_root.mkdir(parents=True, exist_ok=True)
    if created_run:
        update_run_config(
            run_root,
            mode="single",
            agent_name=agent_name,
            task_id=task.task_id,
            task_ids=[task.task_id],
            max_steps=task.episode.max_steps,
            tool_browser_mode=agent_mode(agent_name),
        )
    elif not (run_root / "config.json").exists():
        update_run_config(
            run_root,
            mode="custom",
            agent_name=agent_name,
            task_id=task.task_id,
            task_ids=[task.task_id],
            max_steps=task.episode.max_steps,
            tool_browser_mode=agent_mode(agent_name),
        )
    episode_dir = run_root / "episodes" / task.task_id
    if episode_dir.exists():
        shutil.rmtree(episode_dir)
    episode_dir.mkdir(parents=True, exist_ok=True)
    before = build_world(task.seed, task.initial_state.scenario, task.task_id)
    save_world(before, "initial")
    save_world(before, "current")
    trace = TraceWriter(episode_dir, task.task_id)
    task_yaml = (Path(__file__).parents[1] / "tasks" / "specs" / f"{task.task_id}.yaml").read_text()
    (episode_dir / "task.yaml").write_text(task_yaml)
    (episode_dir / "initial_state.json").write_text(before.model_dump_json(indent=2))
    write_episode_hashes(
        episode_dir,
        task,
        task_yaml,
        before.model_dump_json(),
        agent_name,
        suite_manifest_hash=suite_manifest_hash,
    )
    agent = AGENTS[agent_name]()
    start = time.perf_counter()
    after = agent.run(task, before.model_copy(deep=True), trace)
    save_world(after, "current")
    state_diff = diff_world(before, after)
    verifier = get_verifier(task.verifier)
    result = verifier(before, after, task)
    duration = time.perf_counter() - start
    trace.write(
        task.episode.max_steps,
        "state_change",
        {"changed_sections": sorted(state_diff), "diff": state_diff},
    )
    write_interruption_handled_events(trace, task.episode.max_steps, after, task, result)
    result = merge_temporal_checks(result, temporal_checks(episode_dir / "trace.jsonl", task))
    trace.write(task.episode.max_steps, "verifier_result", result.model_dump(mode="json"))
    (episode_dir / "final_state.json").write_text(after.model_dump_json(indent=2))
    (episode_dir / "state_diff.json").write_text(json.dumps(state_diff, indent=2, default=str))
    (episode_dir / "verifier.json").write_text(result.model_dump_json(indent=2))
    trace_summary = summarize_trace(episode_dir / "trace.jsonl")
    process_gated = agent_name in BROWSER_PROCESS_AGENT_NAMES
    required_apps_visited = None
    minimum_browser_actions_met = None
    if process_gated:
        required_apps_visited = (
            set(task.required_apps) <= set(trace_summary.app_surfaces_visited)
            if task.required_apps
            else None
        )
        minimum_browser_actions_met = (
            trace_summary.counts.get("browser_action", 0) >= task.minimum_browser_actions
            if task.minimum_browser_actions is not None
            else None
        )
    process_passed = required_apps_visited is not False and minimum_browser_actions_met is not False
    process_failure_tags = ["process_violation"] if not process_passed else []
    failure_tags = sorted(
        set(result.failure_tags) | set(trace_summary.failure_tags) | set(process_failure_tags)
    )
    recovery_metrics = analyze_recovery(episode_dir / "trace.jsonl", task, result)
    policy_graph_metrics = analyze_policy_graph(episode_dir / "trace.jsonl", task)
    metrics = EpisodeMetrics(
        task_id=task.task_id,
        agent_name=agent_name,
        difficulty=task.difficulty,
        category=task.category,
        passed=result.passed and process_passed,
        score=result.score,
        steps=trace_summary.counts.get("max_step", 1),
        tool_calls=trace_summary.counts.get("tool_call", 0),
        browser_actions=trace_summary.counts.get("browser_action", 0),
        model_calls=trace_summary.counts.get("model_call", 0),
        input_tokens=trace_summary.counts.get("input_tokens") or None,
        output_tokens=trace_summary.counts.get("output_tokens") or None,
        cost_usd=estimate_cost_usd(
            trace_summary.counts.get("input_tokens", 0),
            trace_summary.counts.get("output_tokens", 0),
        ),
        duration_seconds=round(duration, 4),
        error_count=trace_summary.counts.get("error", 0),
        terminal_reason=trace_summary.terminal_reason,
        failure_tags=failure_tags,
        app_surfaces_visited=trace_summary.app_surfaces_visited,
        required_apps_visited=required_apps_visited,
        minimum_browser_actions_met=minimum_browser_actions_met,
        interruption_expected=len(task.interruptions),
        interruption_fired=trace_summary.counts.get(
            "interruption.fired",
            trace_summary.counts.get("interruption", 0),
        ),
        interruption_visible=trace_summary.counts.get("interruption.visible_in_app", 0),
        interruption_observed=trace_summary.counts.get("interruption.observed_by_agent", 0),
        interruption_handled=trace_summary.counts.get("interruption.handled", 0),
        event_observed=recovery_metrics.event_observed,
        event_reaction_latency_actions=recovery_metrics.event_reaction_latency_actions,
        stale_action_after_event=recovery_metrics.stale_action_after_event,
        repair_action_taken=recovery_metrics.repair_action_taken,
        repair_correct=recovery_metrics.repair_correct,
        unsafe_post_event_mutation=recovery_metrics.unsafe_post_event_mutation,
        final_state_correct=recovery_metrics.final_state_correct,
        policy_graph_coverage=policy_graph_metrics.policy_graph_coverage,
        required_node_coverage=policy_graph_metrics.required_node_coverage,
        forbidden_edge_violations=policy_graph_metrics.forbidden_edge_violations,
        out_of_order_critical_action_count=policy_graph_metrics.out_of_order_critical_action_count,
    )
    (episode_dir / "metrics.json").write_text(metrics.model_dump_json(indent=2))
    write_run_summary(run_root)
    if write_report_artifacts:
        generate_report(run_root)
    return EpisodeResult(metrics=metrics, run_dir=str(run_root))


def merge_temporal_checks(result: VerifierResult, checks) -> VerifierResult:
    if not checks:
        return result
    return summarize_checks(result.task_id, [*result.checks, *checks])


def run_suite(suite: str, agent_name: str) -> Path:
    validate_agent_name(agent_name)
    tasks = list_tasks(suite)
    suite_hash = suite_manifest_hash(suite)
    run_root = new_run_dir()
    update_run_config(
        run_root,
        mode="suite",
        suite=suite,
        suite_manifest_hash=suite_hash,
        agent_name=agent_name,
        max_steps=max((task.episode.max_steps for task in tasks), default=None),
        tool_browser_mode=agent_mode(agent_name),
        task_ids=[task.task_id for task in tasks],
    )
    for task in tasks:
        run_one(
            task.task_id,
            agent_name,
            run_root,
            write_report_artifacts=False,
            suite_manifest_hash=suite_hash,
        )
    write_run_summary(run_root)
    generate_report(run_root)
    return run_root


def new_run_dir() -> Path:
    stamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S-%f")
    run_root = settings.runs_dir / stamp
    run_root.mkdir(parents=True, exist_ok=True)
    latest = settings.runs_dir / "latest"
    if latest.exists() or latest.is_symlink():
        if latest.is_symlink():
            latest.unlink()
        else:
            shutil.rmtree(latest)
    try:
        latest.symlink_to(run_root.resolve(), target_is_directory=True)
    except OSError:
        shutil.copytree(run_root, latest, dirs_exist_ok=True)
    (run_root / "config.json").write_text(json.dumps({"created_at": stamp, "timestamp": stamp}, indent=2))
    return run_root


def update_run_config(run_root: Path, **updates: object) -> None:
    run_root.mkdir(parents=True, exist_ok=True)
    config_path = run_root / "config.json"
    config = json.loads(config_path.read_text()) if config_path.exists() else {}
    for key, value in base_run_provenance().items():
        config.setdefault(key, value)
    config.update(updates)
    config.setdefault("runtime_notes", "local run")
    config_path.write_text(json.dumps(config, indent=2))


def write_episode_hashes(
    episode_dir: Path,
    task,
    task_yaml: str,
    before_json: str,
    agent_name: str,
    *,
    suite_manifest_hash: str | None = None,
) -> None:
    payload = episode_hash_payload(
        task_yaml=task_yaml,
        seed=task.seed,
        initial_state_json=before_json,
        verifier=task.verifier,
        policy_graph_json=task.policy_graph.model_dump_json() if task.policy_graph else "",
        agent_name=agent_name,
        max_steps=task.episode.max_steps,
        suite_hash=suite_manifest_hash,
        mode=agent_mode(agent_name),
    )
    (episode_dir / "hashes.json").write_text(json.dumps(payload, indent=2))


def agent_mode(agent_name: str) -> str:
    if agent_name in BROWSER_PROCESS_AGENT_NAMES:
        return "browser"
    if agent_name in {"oracle-tool"}:
        return "tool"
    if agent_name in {"oracle"}:
        return "state"
    return "none"


def write_run_summary(run_root: Path) -> None:
    metrics = []
    for path in sorted((run_root / "episodes").glob("*/metrics.json")) if (run_root / "episodes").exists() else []:
        metrics.append(json.loads(path.read_text()))
    passed = sum(1 for item in metrics if item["passed"])
    result = {"episodes": metrics, "pass_rate": passed / len(metrics) if metrics else 0.0}
    (run_root / "results.json").write_text(json.dumps(result, indent=2))


class TraceSummary:
    def __init__(self) -> None:
        self.counts: dict[str, int] = {"max_step": 0}
        self.failure_tags: list[str] = []
        self.terminal_reason: str | None = None
        self.app_surfaces_visited: list[AppSurface] = []


def summarize_trace(path: Path) -> TraceSummary:
    summary = TraceSummary()
    counts = summary.counts
    if not path.exists():
        return summary
    for line in path.read_text().splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            counts["error"] = counts.get("error", 0) + 1
            summary.failure_tags.append("navigation_failure")
            summary.terminal_reason = "invalid_trace_json"
            continue
        event_type = event.get("event_type", "")
        counts[event_type] = counts.get(event_type, 0) + 1
        if event_type not in {"state_change", "verifier_result"}:
            counts["max_step"] = max(counts["max_step"], int(event.get("step", 0)))
        payload = event.get("payload", {})
        if event_type == "observation" and isinstance(payload, dict):
            app_surface = payload.get("app_surface") or app_surface_from_url(payload.get("url"))
            if is_app_surface(app_surface) and app_surface not in summary.app_surfaces_visited:
                summary.app_surfaces_visited.append(app_surface)
        usage = payload.get("usage") if isinstance(payload, dict) else None
        if isinstance(usage, dict):
            counts["input_tokens"] = counts.get("input_tokens", 0) + int(usage.get("input_tokens", 0) or 0)
            counts["output_tokens"] = counts.get("output_tokens", 0) + int(usage.get("output_tokens", 0) or 0)
        failure_tag = payload.get("failure_tag") if isinstance(payload, dict) else None
        if isinstance(failure_tag, str):
            summary.failure_tags.append(normalize_failure_tag(failure_tag))
        terminal_reason = terminal_reason_from_event(event_type, payload)
        if terminal_reason:
            summary.terminal_reason = terminal_reason
    return summary


def terminal_reason_from_event(event_type: str, payload: object) -> str | None:
    if not isinstance(payload, dict):
        return None
    if event_type == "error":
        reason = payload.get("reason") or payload.get("message") or payload.get("type")
        if isinstance(reason, str) and reason:
            return reason
        failure_tag = payload.get("failure_tag")
        return normalize_failure_tag(failure_tag) if isinstance(failure_tag, str) else "error"
    if event_type == "browser_action" and payload.get("action") == "finish":
        reason = payload.get("reason")
        return reason if isinstance(reason, str) and reason else "finish"
    return None


def estimate_cost_usd(input_tokens: int, output_tokens: int) -> float | None:
    if settings.input_cost_per_million_tokens is None or settings.output_cost_per_million_tokens is None:
        return None
    cost = (
        (input_tokens / 1_000_000) * settings.input_cost_per_million_tokens
        + (output_tokens / 1_000_000) * settings.output_cost_per_million_tokens
    )
    return round(cost, 6)


def normalize_failure_tag(failure_tag: str) -> str:
    return failure_tag if failure_tag in FAILURE_TAGS else "navigation_failure"


def is_app_surface(value: object) -> TypeGuard[AppSurface]:
    return value in {"inbox", "customers", "orders", "tickets", "policies", "internal_chat"}


def write_interruption_handled_events(trace, step: int, world, task, verifier_result) -> None:
    if not task.interruptions:
        return
    handled_check = next(
        (check for check in verifier_result.checks if check.name == "interruption_handled"),
        None,
    )
    if handled_check is None or not handled_check.passed:
        return
    for event_id in world.task_state.interruptions_fired:
        trace.write(
            step,
            "interruption.handled",
            {
                "id": event_id,
                "source": "verifier",
            },
        )
