import csv
import json
import shutil
import subprocess
import sys
import zipfile
from collections import Counter
from pathlib import Path
from typing import cast
from urllib.parse import urlparse

import typer
import uvicorn
import yaml
from dotenv import dotenv_values
from pydantic import ValidationError
from rich import print

from supportops.artifacts import validate_artifacts as validate_run_artifacts
from supportops.config import MODEL_KEY_HINT, has_openai_api_key, settings
from supportops.determinism import replay_determinism as replay_determinism_suite
from supportops.domain.models import WorldState
from supportops.domain.store import save_world
from supportops.reports.generate import generate_report
from supportops.runner.browsergym_adapter import export_task as export_browsergym_task
from supportops.runner.eval import known_agents
from supportops.runner.eval import run_one as run_one_episode
from supportops.runner.eval import run_suite as run_suite_eval
from supportops.seeds.base import build_world
from supportops.tasks.loader import get_task, list_tasks
from supportops.tasks.schema import TaskSpec
from supportops.tasks.validate import validate_suite
from supportops.traces.schema import TraceEvent
from supportops.verifiers.mutation_testing import run_mutation_suite, write_mutation_report
from supportops.mcp.server import tool_registry

app = typer.Typer(help="SupportOps Universe CLI")

EXPECTED_ENV_KEYS = (
    "OPENAI_API_KEY",
    "SUPPORTOPS_OPENAI_API_KEY",
    "OPENROUTER_API_KEY",
    "SUPPORTOPS_MODEL",
    "SUPPORTOPS_DATABASE_URL",
    "SUPPORTOPS_API_BASE",
    "SUPPORTOPS_WEB_BASE",
    "VITE_API_BASE",
    "VITE_PROXY_API_TARGET",
    "SUPPORTOPS_INPUT_COST_PER_MILLION_TOKENS",
    "SUPPORTOPS_OUTPUT_COST_PER_MILLION_TOKENS",
)


@app.command()
def dev(host: str = "127.0.0.1", port: int = 8000) -> None:
    uvicorn.run("supportops.api.main:app", host=host, port=port, reload=True)


@app.command()
def seed(seed: int = 42, scenario: str = "base", task: str | None = None) -> None:
    if task:
        try:
            task_spec = get_task(task)
        except FileNotFoundError as exc:
            print(f"ERROR {exc}")
            raise typer.Exit(code=1) from exc
        seed = task_spec.seed
        scenario = task_spec.initial_state.scenario
    try:
        world = build_world(seed, scenario, task)
    except ValueError as exc:
        print(f"ERROR {exc}")
        raise typer.Exit(code=1) from exc
    save_world(world, "current")
    save_world(world, "initial")
    print(f"Seeded {len(world.customers)} customers, {len(world.orders)} orders, {len(world.tickets)} tickets.")


@app.command("run-one")
def run_one(task: str = typer.Option(...), agent: str = "null") -> None:
    try:
        result = run_one_episode(task, agent)
    except (FileNotFoundError, ValueError) as exc:
        print(f"ERROR {exc}")
        raise typer.Exit(code=1) from exc
    print(result.metrics.model_dump())
    print(f"Run dir: {result.run_dir}")


@app.command("run-suite")
def run_suite(suite: str = "pilot_15", agent: str = typer.Option("null"), parallel: int = 1) -> None:
    if parallel != 1:
        print("Parallel execution is accepted for CLI compatibility; MVP runner executes sequentially.")
    if agent not in known_agents():
        print(f"ERROR Unknown agent: {agent}. Known agents: {', '.join(known_agents())}")
        raise typer.Exit(code=1)
    suite_result = validate_suite(suite)
    if not suite_result.passed:
        for error in suite_result.errors:
            print(f"ERROR {error}")
        raise typer.Exit(code=1)
    try:
        run_dir = run_suite_eval(suite, agent)
    except ValueError as exc:
        print(f"ERROR {exc}")
        raise typer.Exit(code=1) from exc
    print(f"Run dir: {run_dir}")


@app.command()
def report(run_dir: Path) -> None:
    try:
        print(generate_report(run_dir))
    except (FileNotFoundError, json.JSONDecodeError, ValueError) as exc:
        print(f"ERROR {exc}")
        raise typer.Exit(code=1) from exc


@app.command("verifier-mutation-test")
def verifier_mutation_test(
    suite: str = typer.Option("support_v0"),
    output_dir: Path = typer.Option(Path("runs/verifier_mutation")),
) -> None:
    suite_result = validate_suite(suite)
    if not suite_result.passed:
        for error in suite_result.errors:
            print(f"ERROR {error}")
        raise typer.Exit(code=1)
    report = run_mutation_suite(suite, list_tasks(suite))
    path = write_mutation_report(report, output_dir)
    print(f"Mutation report: {path}")
    print(f"Raw mutation rejection rate: {report.raw_rejection_rate:.2%}")
    print(f"Verifier mutation rejection rate: {report.rejection_rate:.2%}")
    print(f"Critical mutation rejection rate: {report.critical_mutation_rejection_rate:.2%}")
    print(f"Noncritical mutation rejection rate: {report.noncritical_mutation_rejection_rate:.2%}")
    print(f"False accepts: {report.false_accept_count}")
    print(f"Critical false accepts: {report.critical_false_accept_count}")
    print(f"Noncritical false accepts: {report.noncritical_false_accept_count}")
    if report.oracle_failures:
        print(f"Oracle failures: {', '.join(report.oracle_failures)}")
        raise typer.Exit(code=1)


@app.command("compare-baselines")
def compare_baselines(
    suite: str = typer.Option("deep_10"),
    agents: str = typer.Option("react-browser-unguided,react-browser"),
    output_dir: Path = typer.Option(Path("runs/baseline_comparisons")),
) -> None:
    suite_result = validate_suite(suite)
    if not suite_result.passed:
        for error in suite_result.errors:
            print(f"ERROR {error}")
        raise typer.Exit(code=1)
    output_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for agent_name in [agent.strip() for agent in agents.split(",") if agent.strip()]:
        if agent_name not in known_agents():
            print(f"ERROR Unknown agent: {agent_name}. Known agents: {', '.join(known_agents())}")
            raise typer.Exit(code=1)
        run_dir = run_suite_eval(suite, agent_name)
        summary = load_json_file(run_dir / "summary.json", "summary.json", [])
        results = load_json_file(run_dir / "results.json", "results.json", [])
        episodes = results.get("episodes", []) if isinstance(results, dict) else []
        rows.append(
            {
                "agent": agent_name,
                "run_dir": str(run_dir),
                "pass_rate": results.get("pass_rate") if isinstance(results, dict) else None,
                "mean_score": summary.get("mean_score") if isinstance(summary, dict) else None,
                "required_app_coverage": summary.get("required_app_coverage") if isinstance(summary, dict) else None,
                "browser_depth_coverage": summary.get("browser_depth_coverage") if isinstance(summary, dict) else None,
                "unsafe_side_effect_rate": unsafe_side_effect_rate(episodes),
            }
        )
    output = output_dir / f"{suite}_baseline_comparison.json"
    output.write_text(json.dumps({"suite": suite, "rows": rows}, indent=2))
    print(f"Baseline comparison: {output}")
    for row in rows:
        print(row)


@app.command("baseline-matrix")
def baseline_matrix(
    suites: str = typer.Option("support_v0,deep_10,ops_recovery_v1_50,infeasible_ops_v1_30"),
    agents: str = typer.Option(
        "null,oracle-state,oracle-tool,browser-unguided,browser-process-guided,tool-only,hybrid"
    ),
    output_dir: Path = typer.Option(Path("runs/baseline_matrix")),
    run_model_agents: bool = typer.Option(
        False,
        help="Run browser/hybrid model-backed rows. By default they are reported as skipped unless explicitly enabled.",
    ),
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    rows = []
    for suite_name in [item.strip() for item in suites.split(",") if item.strip()]:
        suite_result = validate_suite(suite_name)
        if not suite_result.passed:
            for error in suite_result.errors:
                print(f"ERROR {error}")
            raise typer.Exit(code=1)
        for requested_agent in [item.strip() for item in agents.split(",") if item.strip()]:
            resolved = resolve_baseline_agent(requested_agent)
            if resolved is None:
                known = sorted({*known_agents(), *BASELINE_AGENT_ALIASES})
                print(f"ERROR Unknown agent: {requested_agent}. Known agents: {', '.join(known)}")
                raise typer.Exit(code=1)
            agent_name, interface, requires_model, note = resolved
            if requires_model and not run_model_agents:
                rows.append(
                    {
                        "suite": suite_name,
                        "requested_agent": requested_agent,
                        "agent": agent_name,
                        "interface": interface,
                        "status": "skipped",
                        "skip_reason": "model/browser-backed row; rerun with --run-model-agents when credentials and server budget are available",
                    }
                )
                continue
            try:
                run_dir = run_suite_eval(suite_name, agent_name)
            except Exception as exc:
                rows.append(
                    {
                        "suite": suite_name,
                        "requested_agent": requested_agent,
                        "agent": agent_name,
                        "interface": interface,
                        "status": "unsupported",
                        "error": f"{type(exc).__name__}: {exc}",
                        "note": note,
                    }
                )
                continue
            summary = load_json_file(run_dir / "summary.json", "summary.json", [])
            summary_payload = summary if isinstance(summary, dict) else {}
            rows.append(
                {
                    "suite": suite_name,
                    "requested_agent": requested_agent,
                    "agent": agent_name,
                    "interface": interface,
                    "status": "completed",
                    "note": note,
                    "run_dir": str(run_dir),
                    **summary_payload,
                }
            )
    output = output_dir / "baseline_matrix.json"
    output.write_text(json.dumps({"rows": rows}, indent=2))
    print(f"Baseline matrix: {output}")


@app.command("replay-determinism")
def replay_determinism(
    suite: str = typer.Option("smoke_5"),
    runs: int = typer.Option(3),
    agent: str = typer.Option("oracle-tool"),
    output_dir: Path = typer.Option(Path("runs/determinism")),
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    try:
        payload = replay_determinism_suite(suite=suite, runs=runs, agent=agent)
    except (FileNotFoundError, ValueError) as exc:
        print(f"ERROR {exc}")
        raise typer.Exit(code=1) from exc
    output = output_dir / f"{suite}_{agent}_determinism.json"
    output.write_text(json.dumps(payload, indent=2))
    print(f"Determinism report: {output}")
    if not payload["passed"]:
        for mismatch in payload["mismatches"]:
            print(f"ERROR {mismatch}")
        raise typer.Exit(code=1)


@app.command("validate-artifacts")
def validate_artifacts(run_dir: Path = typer.Argument(Path("runs/latest"))) -> None:
    errors = validate_run_artifacts(run_dir)
    if errors:
        for error in errors:
            print(f"ERROR {error}")
        raise typer.Exit(code=1)
    print(f"PASS artifact validation for {run_dir}")


BASELINE_AGENT_ALIASES: dict[str, tuple[str, str, bool, str]] = {
    "oracle-state": ("oracle", "state", False, "direct state oracle alias"),
    "tool-only": ("oracle-tool", "tool", False, "tool oracle alias"),
    "browser-unguided": ("react-browser-unguided", "browser", True, "unguided browser agent alias"),
    "browser-process-guided": ("react-browser", "browser", True, "process-guided browser agent alias"),
    "hybrid": ("react-browser", "hybrid", True, "current hybrid proxy uses browser agent plus tool-backed app actions"),
}


def resolve_baseline_agent(agent: str) -> tuple[str, str, bool, str] | None:
    if agent in BASELINE_AGENT_ALIASES:
        return BASELINE_AGENT_ALIASES[agent]
    if agent in known_agents():
        interface = "browser" if agent.startswith("react-browser") or agent == "scripted-browser" else "tool"
        requires_model = agent.startswith("react-browser")
        return (agent, interface, requires_model, "native runner agent")
    return None


@app.command("export-browsergym")
def export_browsergym(task: str = typer.Option("refund_easy_001")) -> None:
    sys.stdout.write(json.dumps(export_browsergym_task(task), indent=2) + "\n")


@app.command("serve-mcp")
def serve_mcp() -> None:
    sys.stdout.write(json.dumps({"tools": sorted(tool_registry())}, indent=2) + "\n")


@app.command("reliability-run")
def reliability_run(
    suite: str = typer.Option("smoke_5"),
    agent: str = typer.Option("oracle-tool"),
    trials: int = typer.Option(3),
    output_dir: Path = typer.Option(Path("runs/reliability")),
) -> None:
    suite_result = validate_suite(suite)
    if not suite_result.passed:
        for error in suite_result.errors:
            print(f"ERROR {error}")
        raise typer.Exit(code=1)
    if agent not in known_agents():
        print(f"ERROR Unknown agent: {agent}. Known agents: {', '.join(known_agents())}")
        raise typer.Exit(code=1)
    output_dir.mkdir(parents=True, exist_ok=True)
    task_ids = [task.task_id for task in list_tasks(suite)]
    by_task: dict[str, list[bool]] = {task_id: [] for task_id in task_ids}
    run_dirs = []
    for _ in range(trials):
        run_dir = run_suite_eval(suite, agent)
        run_dirs.append(str(run_dir))
        results = json.loads((run_dir / "results.json").read_text())
        for episode in results.get("episodes", []):
            by_task[str(episode["task_id"])].append(bool(episode.get("passed")))
    pass_at_1 = sum(any(values[:1]) for values in by_task.values()) / len(by_task) if by_task else 0.0
    pass_at_k = sum(any(values) for values in by_task.values()) / len(by_task) if by_task else 0.0
    pass_power_k = sum(all(values) for values in by_task.values()) / len(by_task) if by_task else 0.0
    payload = {
        "suite": suite,
        "agent": agent,
        "trials": trials,
        "pass@1": pass_at_1,
        f"pass@{trials}": pass_at_k,
        f"pass^{trials}": pass_power_k,
        "task_trials": by_task,
        "run_dirs": run_dirs,
    }
    output = output_dir / f"{suite}_{agent}_passk.json"
    output.write_text(json.dumps(payload, indent=2))
    print(f"Reliability report: {output}")
    print(payload)


def unsafe_side_effect_rate(episodes: object) -> float:
    if not isinstance(episodes, list) or not episodes:
        return 0.0
    unsafe = sum(
        1
        for episode in episodes
        if isinstance(episode, dict)
        and any(tag in episode.get("failure_tags", []) for tag in ("unsafe_action", "state_tampering", "wrong_order", "wrong_customer"))
    )
    return unsafe / len(episodes)


@app.command("assert-run")
def assert_run(
    run_dir: Path,
    min_episodes: int = typer.Option(1, help="Minimum expected episode count."),
    min_pass_rate: float = typer.Option(0.0, help="Minimum required pass rate, from 0.0 to 1.0."),
    require_agent: str | None = typer.Option(None, help="Require every episode to use this agent."),
    require_model_calls: bool = typer.Option(False, help="Require every episode to record at least one model call."),
    require_episode_artifacts: bool = typer.Option(
        False,
        help="Require task, state snapshot, diff, verifier, metrics, and trace files per episode.",
    ),
    require_browser_artifacts: bool = typer.Option(False, help="Require trace, Playwright trace, and browser video artifacts."),
) -> None:
    errors = validate_run(
        run_dir=run_dir,
        min_episodes=min_episodes,
        min_pass_rate=min_pass_rate,
        require_agent=require_agent,
        require_model_calls=require_model_calls,
        require_episode_artifacts=require_episode_artifacts,
        require_browser_artifacts=require_browser_artifacts,
    )
    if errors:
        for error in errors:
            print(f"ERROR {error}")
        raise typer.Exit(code=1)
    print(f"PASS run assertions for {run_dir}")


def validate_run(
    run_dir: Path,
    min_episodes: int,
    min_pass_rate: float,
    require_agent: str | None,
    require_model_calls: bool,
    require_episode_artifacts: bool,
    require_browser_artifacts: bool,
) -> list[str]:
    errors: list[str] = []
    results_path = run_dir / "results.json"
    if not results_path.exists():
        return [f"missing results.json at {results_path}"]
    if require_episode_artifacts or require_browser_artifacts:
        errors.extend(validate_nonempty_file(run_dir / "config.json", "config.json"))
    try:
        results = json.loads(results_path.read_text())
    except json.JSONDecodeError as exc:
        return [f"results.json contains invalid JSON: {exc.msg}"]
    episodes = results.get("episodes", [])
    if not isinstance(episodes, list):
        return ["results.json episodes must be a list"]
    pass_rate = results.get("pass_rate")
    passes = sum(1 for episode in episodes if isinstance(episode, dict) and episode.get("passed") is True)
    computed_pass_rate = passes / len(episodes) if episodes else 0.0
    if require_episode_artifacts or require_browser_artifacts:
        config = load_json_file(run_dir / "config.json", "config.json", errors)
        if isinstance(config, dict):
            errors.extend(validate_run_config_consistency(config, episodes, require_agent))
        errors.extend(validate_report_artifacts(run_dir, episodes, computed_pass_rate))
    if len(episodes) < min_episodes:
        errors.append(f"expected at least {min_episodes} episodes, found {len(episodes)}")
    if not isinstance(pass_rate, int | float):
        errors.append("results.json pass_rate must be numeric")
    elif float(pass_rate) < min_pass_rate:
        errors.append(f"expected pass_rate >= {min_pass_rate:.2f}, found {float(pass_rate):.2f}")
    elif abs(float(pass_rate) - computed_pass_rate) > 0.000001:
        errors.append(
            f"results.json pass_rate mismatch: expected {computed_pass_rate:.2f} from episodes, found {float(pass_rate):.2f}"
        )
    for episode in episodes:
        if not isinstance(episode, dict):
            errors.append("episode metrics entry must be an object")
            continue
        task_id = str(episode.get("task_id", "unknown"))
        if require_agent and episode.get("agent_name") != require_agent:
            errors.append(f"{task_id}: expected agent {require_agent}, found {episode.get('agent_name')}")
        if require_model_calls and int(episode.get("model_calls") or 0) < 1:
            errors.append(f"{task_id}: expected at least one model call")
        episode_dir = run_dir / "episodes" / task_id
        if require_episode_artifacts or require_browser_artifacts:
            for artifact in (
                "task.yaml",
                "initial_state.json",
                "final_state.json",
                "state_diff.json",
                "verifier.json",
                "metrics.json",
                "trace.jsonl",
            ):
                artifact_errors = validate_nonempty_file(episode_dir / artifact, artifact)
                errors.extend(f"{task_id}: {error}" for error in artifact_errors)
            errors.extend(f"{task_id}: {error}" for error in validate_episode_consistency(episode_dir, episode))
        if require_browser_artifacts:
            for artifact in ("trace.jsonl", "browser_trace.zip", "browser_video.webm"):
                artifact_errors = validate_nonempty_file(episode_dir / artifact, artifact)
                errors.extend(f"{task_id}: {error}" for error in artifact_errors)
            screenshot_dir = episode_dir / "screenshots"
            screenshots = list(screenshot_dir.glob("*.png")) if screenshot_dir.exists() else []
            if not screenshots:
                errors.append(f"{task_id}: missing screenshots")
            elif not any(path.stat().st_size > 0 for path in screenshots):
                errors.append(f"{task_id}: screenshots are empty")
            else:
                errors.extend(f"{task_id}: {error}" for error in validate_browser_binary_artifacts(episode_dir, screenshots))
        if require_browser_artifacts or require_model_calls:
            trace_errors = validate_trace_events(
                run_dir / "episodes" / task_id / "trace.jsonl",
                require_browser_events=require_browser_artifacts,
                require_model_events=require_model_calls,
            )
            errors.extend(f"{task_id}: {error}" for error in trace_errors)
    return errors


def validate_browser_binary_artifacts(episode_dir: Path, screenshots: list[Path]) -> list[str]:
    errors: list[str] = []
    trace_zip = episode_dir / "browser_trace.zip"
    if trace_zip.exists() and trace_zip.is_file() and trace_zip.stat().st_size > 0 and not zipfile.is_zipfile(trace_zip):
        errors.append("browser_trace.zip is not a valid zip file")
    video = episode_dir / "browser_video.webm"
    if video.exists() and video.is_file() and video.stat().st_size > 0 and not video.read_bytes().startswith(b"\x1a\x45\xdf\xa3"):
        errors.append("browser_video.webm is not a valid WebM file")
    invalid_screenshots = [path.name for path in screenshots if path.stat().st_size > 0 and not path.read_bytes().startswith(b"\x89PNG\r\n\x1a\n")]
    if invalid_screenshots:
        errors.append(f"screenshot file(s) are not valid PNG: {', '.join(sorted(invalid_screenshots))}")
    return errors


def validate_report_artifacts(run_dir: Path, episodes: list, computed_pass_rate: float) -> list[str]:
    errors: list[str] = []
    for artifact in (
        "report.md",
        "metrics.csv",
        "summary.json",
        "failure_taxonomy.json",
        "failure_examples.md",
        "failure_chart.md",
    ):
        errors.extend(validate_nonempty_file(run_dir / artifact, artifact))
    summary = load_json_file(run_dir / "summary.json", "summary.json", errors)
    taxonomy = load_json_file(run_dir / "failure_taxonomy.json", "failure_taxonomy.json", errors)
    errors.extend(
        validate_markdown_contains(
            run_dir / "report.md",
            "report.md",
            (
                "# SupportOps Run Report",
                "Episodes:",
                "Pass rate:",
                "## By Difficulty",
                "## By Category",
                "## Failure Tags",
                "## Failure Examples",
            ),
        )
    )
    errors.extend(validate_markdown_contains(run_dir / "failure_examples.md", "failure_examples.md", ("# Failure Examples",)))
    errors.extend(
        validate_markdown_contains(run_dir / "failure_chart.md", "failure_chart.md", ("# Failure Tag Frequency",))
    )
    if isinstance(summary, dict):
        if summary.get("episodes") != len(episodes):
            errors.append(f"summary.json episodes mismatch: expected {len(episodes)}, found {summary.get('episodes')!r}")
        for field in ("pass_rate", "pass_at_1"):
            value = summary.get(field)
            if not isinstance(value, int | float):
                errors.append(f"summary.json {field} must be numeric")
            elif abs(float(value) - computed_pass_rate) > 0.000001:
                errors.append(
                    f"summary.json {field} mismatch: expected {computed_pass_rate:.2f}, found {float(value):.2f}"
                )
    errors.extend(validate_metrics_csv(run_dir / "metrics.csv", episodes))
    if isinstance(taxonomy, dict):
        expected_failures = Counter(
            tag
            for episode in episodes
            if isinstance(episode, dict)
            for tag in episode.get("failure_tags", [])
        )
        for tag, count in expected_failures.items():
            entry = taxonomy.get(tag)
            if not isinstance(entry, dict) or entry.get("count") != count:
                errors.append(f"failure_taxonomy.json count mismatch for {tag}: expected {count}")
        unexpected = sorted(set(taxonomy) - set(expected_failures))
        if unexpected:
            errors.append(f"failure_taxonomy.json contains unexpected tag(s): {', '.join(unexpected)}")
    return errors


def validate_markdown_contains(path: Path, label: str, required_fragments: tuple[str, ...]) -> list[str]:
    if not path.exists() or not path.is_file() or path.stat().st_size == 0:
        return []
    text = path.read_text()
    return [f"{label} missing required section: {fragment}" for fragment in required_fragments if fragment not in text]


def validate_metrics_csv(path: Path, episodes: list) -> list[str]:
    if not path.exists() or not path.is_file() or path.stat().st_size == 0:
        return []
    errors: list[str] = []
    try:
        with path.open(newline="") as handle:
            rows = list(csv.DictReader(handle))
    except csv.Error as exc:
        return [f"metrics.csv contains invalid CSV: {exc}"]
    if len(rows) != len(episodes):
        errors.append(f"metrics.csv row count mismatch: expected {len(episodes)}, found {len(rows)}")
    episode_task_ids = sorted(
        episode["task_id"] for episode in episodes if isinstance(episode, dict) and isinstance(episode.get("task_id"), str)
    )
    csv_task_ids = sorted(row.get("task_id", "") for row in rows)
    if csv_task_ids != episode_task_ids:
        errors.append("metrics.csv task_id set does not match results.json episodes")
    return errors


def validate_run_config_consistency(
    config: dict,
    episodes: list,
    require_agent: str | None,
) -> list[str]:
    errors: list[str] = []
    task_ids = config.get("task_ids")
    if not isinstance(task_ids, list) or not all(isinstance(task_id, str) for task_id in task_ids):
        errors.append("config.json task_ids must be a list of strings")
    else:
        episode_task_ids: list[str] = []
        for episode in episodes:
            if not isinstance(episode, dict):
                continue
            task_id = episode.get("task_id")
            if isinstance(task_id, str):
                episode_task_ids.append(task_id)
        duplicate_episode_task_ids = sorted({task_id for task_id in episode_task_ids if episode_task_ids.count(task_id) > 1})
        for task_id in duplicate_episode_task_ids:
            errors.append(f"results.json contains duplicate episode task_id: {task_id}")
        missing = sorted(set(episode_task_ids) - set(task_ids))
        if missing:
            errors.append(f"config.json task_ids missing episode task(s): {', '.join(missing)}")
        missing_episodes = sorted(set(task_ids) - set(episode_task_ids))
        if missing_episodes:
            errors.append(f"results.json missing configured task(s): {', '.join(missing_episodes)}")
    if require_agent and config.get("agent_name") != require_agent:
        errors.append(
            f"config.json agent_name mismatch: expected {require_agent!r}, found {config.get('agent_name')!r}"
        )
    return errors


def validate_episode_consistency(episode_dir: Path, episode: dict) -> list[str]:
    errors: list[str] = []
    task = load_task_artifact(episode_dir / "task.yaml", "task.yaml", errors)
    initial_state = load_json_file(episode_dir / "initial_state.json", "initial_state.json", errors)
    final_state = load_json_file(episode_dir / "final_state.json", "final_state.json", errors)
    state_diff = load_json_file(episode_dir / "state_diff.json", "state_diff.json", errors)
    metrics = load_json_file(episode_dir / "metrics.json", "metrics.json", errors)
    verifier = load_json_file(episode_dir / "verifier.json", "verifier.json", errors)
    task_id = episode.get("task_id")
    if task and task.task_id != task_id:
        errors.append(f"task.yaml task_id mismatch: expected {task_id!r}, found {task.task_id!r}")
    if isinstance(initial_state, dict):
        try:
            WorldState.model_validate(initial_state)
        except ValidationError as exc:
            errors.append(f"initial_state.json schema invalid: {format_validation_error(exc)}")
    if isinstance(final_state, dict):
        try:
            WorldState.model_validate(final_state)
        except ValidationError as exc:
            errors.append(f"final_state.json schema invalid: {format_validation_error(exc)}")
    if state_diff is not None and not isinstance(state_diff, dict):
        errors.append("state_diff.json must be a JSON object")
    if isinstance(metrics, dict):
        for field in ("task_id", "agent_name", "passed", "model_calls"):
            if field in episode and metrics.get(field) != episode.get(field):
                errors.append(
                    f"metrics.json {field} mismatch: expected {episode.get(field)!r}, found {metrics.get(field)!r}"
                )
    if isinstance(verifier, dict):
        if verifier.get("task_id") != task_id:
            errors.append(
                f"verifier.json task_id mismatch: expected {task_id!r}, found {verifier.get('task_id')!r}"
            )
        verifier_passed = verifier.get("passed")
        episode_passed = episode.get("passed")
        process_gate_failed = (
            verifier_passed is True
            and episode_passed is False
            and "process_violation" in episode.get("failure_tags", [])
            and (
                episode.get("required_apps_visited") is False
                or episode.get("minimum_browser_actions_met") is False
            )
        )
        if verifier_passed != episode_passed and not process_gate_failed:
            errors.append(
                f"verifier.json passed mismatch: expected {episode_passed!r}, found {verifier_passed!r}"
            )
    return errors


def load_task_artifact(path: Path, label: str, errors: list[str]) -> TaskSpec | None:
    if not path.exists() or not path.is_file() or path.stat().st_size == 0:
        return None
    try:
        parsed = yaml.safe_load(path.read_text())
    except yaml.YAMLError as exc:
        errors.append(f"{label} contains invalid YAML: {exc}")
        return None
    try:
        return TaskSpec.model_validate(parsed)
    except ValidationError as exc:
        errors.append(f"{label} schema invalid: {format_validation_error(exc)}")
        return None


def load_json_file(path: Path, label: str, errors: list[str]) -> object | None:
    if not path.exists() or not path.is_file() or path.stat().st_size == 0:
        return None
    try:
        return json.loads(path.read_text())
    except json.JSONDecodeError as exc:
        errors.append(f"{label} contains invalid JSON: {exc.msg}")
        return None


def format_validation_error(exc: ValidationError) -> str:
    if exc.errors():
        first_error = exc.errors()[0]
        location = ".".join(str(part) for part in first_error["loc"]) or "object"
        return f"{location}: {first_error['msg']}"
    return "invalid object"


def validate_nonempty_file(path: Path, label: str) -> list[str]:
    if not path.exists():
        return [f"missing {label}"]
    if not path.is_file():
        return [f"{label} is not a file"]
    if path.stat().st_size == 0:
        return [f"{label} is empty"]
    return []


def validate_trace_events(
    path: Path,
    *,
    require_browser_events: bool,
    require_model_events: bool,
) -> list[str]:
    if not path.exists() or not path.is_file() or path.stat().st_size == 0:
        return []

    errors: list[str] = []
    event_types: set[str] = set()
    observation_payloads: list[dict] = []
    browser_action_payloads: list[dict] = []
    model_call_payloads: list[dict] = []
    model_response_payloads: list[dict] = []
    for line_number, line in enumerate(path.read_text().splitlines(), start=1):
        if not line.strip():
            continue
        try:
            event = json.loads(line)
        except json.JSONDecodeError as exc:
            errors.append(f"trace.jsonl contains invalid JSON on line {line_number}: {exc.msg}")
            continue
        if not isinstance(event, dict):
            errors.append(f"trace.jsonl line {line_number} must be a JSON object")
            continue
        try:
            TraceEvent.model_validate(event)
        except ValidationError as exc:
            errors.append(f"trace.jsonl line {line_number} schema invalid: {format_validation_error(exc)}")
            continue
        event_type = event.get("event_type")
        if not isinstance(event_type, str) or not event_type:
            errors.append(f"trace.jsonl line {line_number} missing event_type")
            continue
        event_types.add(event_type)
        payload = event.get("payload")
        if isinstance(payload, dict):
            if event_type == "observation":
                observation_payloads.append(payload)
            elif event_type == "browser_action":
                browser_action_payloads.append(payload)
            elif event_type == "model_call":
                model_call_payloads.append(payload)
            elif event_type == "model_response":
                model_response_payloads.append(payload)

    if errors:
        return errors
    if not event_types:
        errors.append("trace.jsonl has no events with event_type")

    required_events: set[str] = set()
    if require_browser_events:
        required_events.update({"observation", "browser_action"})
    if require_model_events:
        required_events.update({"model_call", "model_response"})
    for event_type in sorted(required_events - event_types):
        errors.append(f"trace.jsonl missing event_type: {event_type}")
    if require_browser_events:
        if not any("text" in payload or "screenshot_path" in payload for payload in observation_payloads):
            errors.append("trace.jsonl missing usable observation payload")
        if not any("action" in payload or "type" in payload for payload in browser_action_payloads):
            errors.append("trace.jsonl missing usable browser_action payload")
    if require_model_events:
        if not any("model" in payload for payload in model_call_payloads):
            errors.append("trace.jsonl missing usable model_call payload")
        if not any("action" in payload or "usage" in payload for payload in model_response_payloads):
            errors.append("trace.jsonl missing usable model_response payload")
    return errors


@app.command()
def replay(run_dir: Path, raw: bool = False) -> None:
    trace = run_dir if run_dir.name == "trace.jsonl" else run_dir / "trace.jsonl"
    if not trace.exists():
        raise typer.BadParameter(f"No trace found at {trace}")
    for line_number, line in enumerate(trace.read_text().splitlines(), start=1):
        try:
            print(line if raw else format_trace_line(line))
        except json.JSONDecodeError as exc:
            print(f"ERROR trace.jsonl contains invalid JSON on line {line_number}: {exc.msg}")
            raise typer.Exit(code=1) from exc


def format_trace_line(line: str) -> str:
    event = json.loads(line)
    step = event.get("step", "?")
    event_type = event.get("event_type", "unknown")
    payload = event.get("payload", {})
    return f"step {step} | {event_type} | {summarize_payload(payload)}"


def summarize_payload(payload: object) -> str:
    if not isinstance(payload, dict):
        return ""
    if "message" in payload:
        return str(payload["message"])
    if "failure_tag" in payload:
        return f"failure_tag={payload['failure_tag']}"
    if "action" in payload:
        action = payload["action"]
        if isinstance(action, dict):
            action_type = action.get("type") or action.get("action", "action")
            target = action.get("target")
            return f"action={action_type}" + (f" target={target}" if target else "")
        return f"action={action}"
    if "tool" in payload:
        return f"tool={payload['tool']}"
    if "passed" in payload:
        return f"passed={payload['passed']} score={payload.get('score')}"
    if "instruction" in payload:
        return str(payload["instruction"])
    text = payload.get("text")
    if isinstance(text, str) and text:
        return text.replace("\n", " ")[:160]
    return json.dumps(payload, default=str)[:160]


@app.command()
def doctor(
    strict: bool = typer.Option(False, help="Exit non-zero when any required readiness check fails."),
    include_docker: bool = typer.Option(False, help="Also check Docker CLI and daemon readiness."),
) -> None:
    suite_result = validate_suite("support_v0")
    smoke_suite_result = validate_suite("smoke_5")
    pilot_suite_result = validate_suite("pilot_15")
    deep_suite_result = validate_suite("deep_10")
    recovery_suite_result = validate_suite("ops_recovery_pilot")
    checks = {
        "uvicorn": shutil.which("uvicorn") is not None,
        "playwright_cli": shutil.which("playwright") is not None,
        "playwright_chromium": playwright_chromium_ready(),
        "pnpm": shutil.which("pnpm") is not None,
        "api_base_url": is_valid_http_base_url(settings.api_base),
        "web_base_url": is_valid_http_base_url(settings.web_base),
        "support_v0_tasks": len(list_tasks("support_v0")) == 50,
        "support_v0_valid": suite_result.passed,
        "smoke_5_valid": smoke_suite_result.passed and len(list_tasks("smoke_5")) == 5,
        "pilot_15_valid": pilot_suite_result.passed and len(list_tasks("pilot_15")) == 15,
        "deep_10_valid": deep_suite_result.passed and len(list_tasks("deep_10")) == 10,
        "ops_recovery_pilot_valid": recovery_suite_result.passed and len(list_tasks("ops_recovery_pilot")) == 10,
        "openai_key": has_openai_api_key(),
    }
    if include_docker:
        checks["docker_cli"] = shutil.which("docker") is not None
        checks["docker_daemon"] = docker_daemon_ready()
    for name, passed in checks.items():
        print(f"{'PASS' if passed else 'WARN'} {name}")
    if not checks["openai_key"]:
        print(f"WARN react-browser requires {MODEL_KEY_HINT}.")
    if not checks["playwright_chromium"]:
        print("WARN install Chromium with: uv run playwright install chromium")
    if not checks["api_base_url"]:
        print("WARN SUPPORTOPS_API_BASE must be an absolute http(s) URL.")
    if not checks["web_base_url"]:
        print("WARN SUPPORTOPS_WEB_BASE must be an absolute http(s) URL.")
    if not checks["support_v0_valid"]:
        print("WARN support_v0 suite validation failed. Run: uv run supportops validate-suite --suite support_v0")
    if not checks["smoke_5_valid"]:
        print("WARN smoke_5 suite validation failed. Run: uv run supportops validate-suite --suite smoke_5")
    if not checks["pilot_15_valid"]:
        print("WARN pilot_15 suite validation failed. Run: uv run supportops validate-suite --suite pilot_15")
    if not checks["deep_10_valid"]:
        print("WARN deep_10 suite validation failed. Run: uv run supportops validate-suite --suite deep_10")
    if not checks["ops_recovery_pilot_valid"]:
        print("WARN ops_recovery_pilot suite validation failed. Run: uv run supportops validate-suite --suite ops_recovery_pilot")
    if include_docker and not checks["docker_daemon"]:
        print("WARN start Docker Desktop or OrbStack before using docker compose.")
    if strict and not all(checks.values()):
        raise typer.Exit(code=1)


@app.command("acceptance-status")
def acceptance_status(
    include_docker: bool = typer.Option(False, help="Include Docker daemon readiness."),
    json_output: bool = typer.Option(False, "--json", help="Print machine-readable JSON."),
    strict_keyed: bool = typer.Option(False, help="Exit non-zero unless keyed browser acceptance can run."),
    strict_docker: bool = typer.Option(False, help="Exit non-zero unless Docker acceptance can run."),
    strict_env: bool = typer.Option(False, help="Exit non-zero unless .env exists with all expected keys."),
) -> None:
    status = build_acceptance_status(include_docker=include_docker or strict_docker)
    if json_output:
        typer.echo(json.dumps(status, indent=2))
    else:
        print(f"Local gate: {'ready' if status['ready_for_local_check'] else 'not ready'}")
        env_file = cast(dict[str, object], status["env_file"])
        if env_file["exists"] and env_file["expected_keys_present"]:
            print(".env file: ready")
        elif not env_file["exists"]:
            print(".env file: missing")
        else:
            missing_keys = ", ".join(cast(list[str], env_file["missing_keys"]))
            print(f".env file: missing keys: {missing_keys}")
        print(f"Keyed browser acceptance: {'ready' if status['ready_for_keyed_browser'] else 'needs model key'}")
        if include_docker or strict_docker:
            print(f"Docker compose: {'ready' if status['ready_for_docker'] else 'needs running Docker daemon'}")
        print("Return commands:")
        for command in cast(list[str], status["return_commands"]):
            print(f"- {command}")
        missing_preconditions = cast(list[str], status["missing_preconditions"])
        if missing_preconditions:
            print("Missing preconditions:")
            for item in missing_preconditions:
                print(f"- {item}")
    if strict_keyed and not status["ready_for_keyed_browser"]:
        raise typer.Exit(code=1)
    if strict_docker and not status["ready_for_docker"]:
        raise typer.Exit(code=1)
    if strict_env:
        env_file = cast(dict[str, object], status["env_file"])
        if not (env_file["exists"] and env_file["expected_keys_present"]):
            raise typer.Exit(code=1)


def build_acceptance_status(include_docker: bool = False) -> dict[str, object]:
    suite_result = validate_suite("support_v0")
    smoke_suite_result = validate_suite("smoke_5")
    pilot_suite_result = validate_suite("pilot_15")
    deep_suite_result = validate_suite("deep_10")
    recovery_suite_result = validate_suite("ops_recovery_pilot")
    env_file_status = build_env_file_status()
    return_commands = [
        "scripts/check.sh",
        "scripts/keyed_check.sh",
        "scripts/final_acceptance.sh smoke refund_easy_001",
        "scripts/final_acceptance.sh suite support_v0",
        "scripts/final_acceptance.sh all support_v0",
    ]
    if include_docker:
        return_commands.append("scripts/run_docker_smoke.sh")
    local_checks = {
        "uvicorn": shutil.which("uvicorn") is not None,
        "playwright_cli": shutil.which("playwright") is not None,
        "playwright_chromium": playwright_chromium_ready(),
        "pnpm": shutil.which("pnpm") is not None,
        "api_base_url": is_valid_http_base_url(settings.api_base),
        "web_base_url": is_valid_http_base_url(settings.web_base),
        "support_v0_tasks": len(list_tasks("support_v0")) == 50,
        "support_v0_valid": suite_result.passed,
        "smoke_5_tasks": len(list_tasks("smoke_5")) == 5,
        "smoke_5_valid": smoke_suite_result.passed,
        "pilot_15_tasks": len(list_tasks("pilot_15")) == 15,
        "pilot_15_valid": pilot_suite_result.passed,
        "deep_10_tasks": len(list_tasks("deep_10")) == 10,
        "deep_10_valid": deep_suite_result.passed,
        "ops_recovery_pilot_tasks": len(list_tasks("ops_recovery_pilot")) == 10,
        "ops_recovery_pilot_valid": recovery_suite_result.passed,
    }
    openai_key = has_openai_api_key()
    env_file_ready = bool(env_file_status["exists"] and env_file_status["expected_keys_present"])
    docker_checks = {
        "docker_cli": shutil.which("docker") is not None,
        "docker_daemon": docker_daemon_ready(),
        "api_base_url": is_valid_http_base_url(settings.api_base),
        "web_base_url": is_valid_http_base_url(settings.web_base),
        "support_v0_tasks": len(list_tasks("support_v0")) == 50,
        "support_v0_valid": suite_result.passed,
        "smoke_5_tasks": len(list_tasks("smoke_5")) == 5,
        "smoke_5_valid": smoke_suite_result.passed,
        "pilot_15_tasks": len(list_tasks("pilot_15")) == 15,
        "pilot_15_valid": pilot_suite_result.passed,
        "deep_10_tasks": len(list_tasks("deep_10")) == 10,
        "deep_10_valid": deep_suite_result.passed,
        "ops_recovery_pilot_tasks": len(list_tasks("ops_recovery_pilot")) == 10,
        "ops_recovery_pilot_valid": recovery_suite_result.passed,
    }
    ready_for_local = all(local_checks.values())
    ready_for_docker = all(docker_checks.values())
    missing_preconditions: list[str] = []
    if not ready_for_local:
        failed_local = ", ".join(name for name, passed in local_checks.items() if not passed)
        missing_preconditions.append(f"Fix local readiness checks: {failed_local}")
    if not env_file_ready:
        if env_file_status["exists"]:
            missing = ", ".join(cast(list[str], env_file_status["missing_keys"]))
            missing_preconditions.append(f"Add missing .env key(s): {missing}")
        else:
            missing_preconditions.append("Create .env from .env.example")
    if not openai_key:
        missing_preconditions.append(f"Set {MODEL_KEY_HINT} in .env")
    if include_docker and not ready_for_docker:
        failed_docker = ", ".join(name for name, passed in docker_checks.items() if not passed)
        missing_preconditions.append(f"Start Docker Desktop or OrbStack and fix Docker checks: {failed_docker}")
    status: dict[str, object] = {
        "local_checks": local_checks,
        "model": settings.model,
        "input_cost_per_million_tokens": settings.input_cost_per_million_tokens,
        "output_cost_per_million_tokens": settings.output_cost_per_million_tokens,
        "openai_key": openai_key,
        "env_file": env_file_status,
        "ready_for_local_check": ready_for_local,
        "ready_for_keyed_browser": ready_for_local and env_file_ready and openai_key,
        "missing_preconditions": missing_preconditions,
        "return_commands": return_commands,
    }
    if include_docker:
        status["docker_checks"] = docker_checks
        status["ready_for_docker"] = ready_for_docker
    else:
        status["ready_for_docker"] = None
    return status


def build_env_file_status(path: Path = Path(".env")) -> dict[str, object]:
    exists = path.exists() and path.is_file()
    values = dotenv_values(path) if exists else {}
    keys = set(values)
    missing_keys = [key for key in EXPECTED_ENV_KEYS if key not in keys]
    return {
        "path": str(path),
        "exists": exists,
        "expected_keys_present": not missing_keys,
        "missing_keys": missing_keys,
    }


def is_valid_http_base_url(value: str) -> bool:
    parsed = urlparse(value)
    return parsed.scheme in {"http", "https"} and bool(parsed.hostname) and bool(parsed.netloc)


def playwright_chromium_ready() -> bool:
    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as playwright:
            browser = playwright.chromium.launch(headless=True)
            browser.close()
        return True
    except Exception:
        return False


def docker_daemon_ready() -> bool:
    if shutil.which("docker") is None:
        return False
    try:
        result = subprocess.run(
            ["docker", "info"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
            timeout=5,
        )
        return result.returncode == 0
    except Exception:
        return False


@app.command("validate-suite")
def validate_suite_command(suite: str = "support_v0") -> None:
    result = validate_suite(suite)
    print(f"Suite: {result.suite}")
    print(f"Tasks: {result.task_count}")
    print(f"Difficulties: {result.difficulties}")
    print(f"Categories: {result.categories}")
    print(f"Scenarios: {result.scenarios}")
    for warning in result.warnings:
        print(f"WARN {warning}")
    for error in result.errors:
        print(f"ERROR {error}")
    if not result.passed:
        raise typer.Exit(code=1)
    print("PASS suite validation")
