import json
from collections import Counter, defaultdict
import csv
from pathlib import Path
from typing import Any

import yaml


def generate_report(run_dir: Path) -> str:
    results_path = run_dir / "results.json"
    if not results_path.exists():
        raise FileNotFoundError(f"Missing results.json at {results_path}")
    data = json.loads(results_path.read_text())
    episodes = data.get("episodes", [])
    validate_report_input(data, episodes)
    by_agent = defaultdict(list)
    by_difficulty = defaultdict(list)
    by_category = defaultdict(list)
    failures: Counter[str] = Counter()
    terminal_reasons: Counter[str] = Counter()
    for episode in episodes:
        by_agent[episode["agent_name"]].append(episode)
        by_difficulty[episode.get("difficulty", "unknown")].append(episode)
        by_category[episode.get("category", "unknown")].append(episode)
        failures.update(episode.get("failure_tags", []))
        if episode.get("terminal_reason"):
            terminal_reasons.update([episode["terminal_reason"]])
    lines = ["# SupportOps Run Report", ""]
    lines.append(f"Episodes: {len(episodes)}")
    lines.append(f"Pass rate: {data.get('pass_rate', 0):.2%}")
    lines.append(f"pass@1: {data.get('pass_rate', 0):.2%}")
    lines.append(f"Mean score: {average([episode.get('score', 0) for episode in episodes]):.2f}")
    lines.append(f"Average steps: {average([episode.get('steps', 0) for episode in episodes]):.1f}")
    lines.append(f"Average tool calls: {average([episode.get('tool_calls', 0) for episode in episodes]):.1f}")
    lines.append(f"Average browser actions: {average([episode.get('browser_actions', 0) for episode in episodes]):.1f}")
    lines.append(f"Average app surfaces visited: {average([len(episode.get('app_surfaces_visited', [])) for episode in episodes]):.1f}")
    lines.append(f"Average model calls: {average([episode.get('model_calls', 0) for episode in episodes]):.1f}")
    lines.append(f"Average errors: {average([episode.get('error_count', 0) for episode in episodes]):.1f}")
    lines.append(f"Average latency: {average([episode.get('duration_seconds', 0) for episode in episodes]):.3f}s")
    lines.append(f"Total cost: {format_cost(sum_costs(episodes))}")
    lines.append(f"Cost per successful task: {format_cost(cost_per_success(episodes))}")
    lines.append(f"Policy-violation rate: {tag_rate(episodes, 'policy_violation'):.2%}")
    lines.append(f"Interruption success rate: {interruption_success_rate(episodes):.2%}")
    lines.append(f"Interruption fire rate: {interruption_fire_rate(episodes):.2%}")
    lines.append(f"Interruption visibility rate: {interruption_visibility_rate(episodes):.2%}")
    lines.append(f"Interruption observation rate: {interruption_observation_rate(episodes):.2%}")
    lines.append(f"Interruption handled rate: {interruption_handled_rate(episodes):.2%}")
    lines.append(f"Recovery event-observed rate: {optional_bool_rate(episodes, 'event_observed'):.2%}")
    lines.append(f"Recovery repair-correct rate: {optional_bool_rate(episodes, 'repair_correct'):.2%}")
    lines.append(f"Unsafe post-event mutation-free rate: {optional_bool_rate(episodes, 'unsafe_post_event_mutation', invert=True):.2%}")
    lines.append(f"Mean policy graph coverage: {optional_number_average(episodes, 'policy_graph_coverage'):.2%}")
    lines.append(f"Mean required-node coverage: {optional_number_average(episodes, 'required_node_coverage'):.2%}")
    lines.append(f"Forbidden-edge violations: {sum_int_field(episodes, 'forbidden_edge_violations')}")
    lines.append(f"Out-of-order critical actions: {sum_int_field(episodes, 'out_of_order_critical_action_count')}")
    lines.append(f"Required-app coverage: {optional_bool_rate(episodes, 'required_apps_visited'):.2%}")
    lines.append(f"Browser-depth coverage: {optional_bool_rate(episodes, 'minimum_browser_actions_met'):.2%}")
    lines.append("")
    lines.append("| Agent | Tasks | Passes | Mean score | Avg steps | Avg tools | Avg model calls | Avg latency |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|")
    for agent, items in sorted(by_agent.items()):
        passes = sum(1 for item in items if item["passed"])
        mean = sum(item["score"] for item in items) / len(items)
        lines.append(
            f"| {agent} | {len(items)} | {passes} | {mean:.2f} | "
            f"{avg_field(items, 'steps'):.1f} | {avg_field(items, 'tool_calls'):.1f} | "
            f"{avg_field(items, 'model_calls'):.1f} | {avg_field(items, 'duration_seconds'):.3f}s |"
        )
    lines.append("")
    lines.append("## By Difficulty")
    lines.append("| Difficulty | Tasks | Passes | Mean score |")
    lines.append("|---|---:|---:|---:|")
    for difficulty, items in sorted(by_difficulty.items()):
        passes = sum(1 for item in items if item["passed"])
        mean = sum(item["score"] for item in items) / len(items)
        lines.append(f"| {difficulty} | {len(items)} | {passes} | {mean:.2f} |")
    lines.append("")
    lines.append("## By Category")
    lines.append("| Category | Tasks | Passes | Mean score |")
    lines.append("|---|---:|---:|---:|")
    for category, items in sorted(by_category.items()):
        passes = sum(1 for item in items if item["passed"])
        mean = sum(item["score"] for item in items) / len(items)
        lines.append(f"| {category} | {len(items)} | {passes} | {mean:.2f} |")
    lines.append("")
    lines.append("## Failure Tags")
    if failures:
        for tag, count in failures.most_common():
            lines.append(f"- `{tag}`: {count}")
    else:
        lines.append("No failures.")
    lines.append("")
    lines.append("## Failure Tag Frequency")
    chart_lines = failure_chart_lines(failures)
    lines.extend(chart_lines if chart_lines else ["No failures."])
    lines.append("")
    lines.append("## Terminal Reasons")
    if terminal_reasons:
        for reason, count in terminal_reasons.most_common():
            lines.append(f"- `{reason}`: {count}")
    else:
        lines.append("No terminal reasons recorded.")
    lines.append("")
    lines.append("## Failure Examples")
    examples = collect_failure_examples(run_dir, limit=5)
    if examples:
        for example in examples:
            lines.append(f"### {example['task_id']}")
            if example.get("difficulty") or example.get("category"):
                lines.append(f"- Difficulty/category: {example.get('difficulty', 'unknown')} / {example.get('category', 'unknown')}")
            lines.append(f"- Score: {example['score']:.2f}")
            lines.append(f"- Failure tags: {', '.join(example['failure_tags'])}")
            if example.get("instruction"):
                lines.append(f"- Instruction: {example['instruction']}")
            lines.append(f"- Replay: `uv run supportops replay {example['trace_path']}`")
            for check in example["failed_checks"][:3]:
                lines.append(f"- `{check['name']}`: {check['message']}")
            lines.append("")
    else:
        lines.append("No failing episodes in this run.")
    report = "\n".join(lines) + "\n"
    (run_dir / "report.md").write_text(report)
    write_failure_examples_doc(run_dir, examples)
    write_failure_gallery_doc(run_dir, examples)
    write_metrics_csv(run_dir, episodes)
    write_summary_json(run_dir, episodes, failures, terminal_reasons)
    write_failure_taxonomy_json(run_dir, failures)
    write_failure_chart(run_dir, chart_lines)
    return report


def validate_report_input(data: dict[str, Any], episodes: object) -> None:
    if not isinstance(episodes, list):
        raise ValueError("results.json episodes must be a list")
    pass_rate = data.get("pass_rate", 0)
    if not isinstance(pass_rate, int | float):
        raise ValueError("results.json pass_rate must be numeric")
    required_fields = {"task_id", "agent_name", "passed", "score"}
    for index, episode in enumerate(episodes, start=1):
        if not isinstance(episode, dict):
            raise ValueError(f"results.json episode {index} must be an object")
        missing = sorted(required_fields - set(episode))
        if missing:
            raise ValueError(f"results.json episode {index} missing required field(s): {', '.join(missing)}")


def average(values: list[float | int | None]) -> float:
    present = [float(value or 0) for value in values]
    return sum(present) / len(present) if present else 0.0


def avg_field(items: list[dict[str, Any]], field: str) -> float:
    return average([item.get(field, 0) for item in items])


def sum_costs(episodes: list[dict[str, Any]]) -> float | None:
    costs = [float(episode["cost_usd"]) for episode in episodes if episode.get("cost_usd") is not None]
    if not costs:
        return None
    return float(sum(costs))


def cost_per_success(episodes: list[dict[str, Any]]) -> float | None:
    total = sum_costs(episodes)
    successes = sum(1 for episode in episodes if bool(episode.get("passed")))
    if total is None or successes == 0:
        return None
    return total / successes


def format_cost(value: float | None) -> str:
    return "n/a" if value is None else f"${value:.4f}"


def tag_rate(episodes: list[dict[str, Any]], tag: str) -> float:
    if not episodes:
        return 0.0
    tagged = sum(1 for episode in episodes if tag in episode.get("failure_tags", []))
    return tagged / len(episodes)


def optional_bool_rate(episodes: list[dict[str, Any]], field: str, *, invert: bool = False) -> float:
    applicable = [episode for episode in episodes if episode.get(field) is not None]
    if not applicable:
        return 1.0
    if invert:
        return sum(1 for episode in applicable if episode.get(field) is False) / len(applicable)
    return sum(1 for episode in applicable if episode.get(field) is True) / len(applicable)


def optional_number_average(episodes: list[dict[str, Any]], field: str) -> float:
    values = [float(episode[field]) for episode in episodes if episode.get(field) is not None]
    return sum(values) / len(values) if values else 0.0


def sum_int_field(episodes: list[dict[str, Any]], field: str) -> int:
    return sum(int(episode.get(field, 0) or 0) for episode in episodes)


def interruption_success_rate(episodes: list[dict[str, Any]]) -> float:
    interruption_tasks = [
        episode for episode in episodes if episode.get("category") == "interruptions"
    ]
    if not interruption_tasks:
        return 1.0
    successes = sum(
        1
        for episode in interruption_tasks
        if "missed_interruption" not in episode.get("failure_tags", [])
    )
    return successes / len(interruption_tasks)


def interruption_fire_rate(episodes: list[dict[str, Any]]) -> float:
    expected = sum(int(episode.get("interruption_expected", 0) or 0) for episode in episodes)
    if expected == 0:
        return 1.0
    fired = sum(int(episode.get("interruption_fired", 0) or 0) for episode in episodes)
    return fired / expected


def interruption_visibility_rate(episodes: list[dict[str, Any]]) -> float:
    fired = sum(int(episode.get("interruption_fired", 0) or 0) for episode in episodes)
    if fired == 0:
        return 1.0
    visible = sum(int(episode.get("interruption_visible", 0) or 0) for episode in episodes)
    return visible / fired


def interruption_observation_rate(episodes: list[dict[str, Any]]) -> float:
    fired = sum(int(episode.get("interruption_fired", 0) or 0) for episode in episodes)
    if fired == 0:
        return 1.0
    observed = sum(int(episode.get("interruption_observed", 0) or 0) for episode in episodes)
    return observed / fired


def interruption_handled_rate(episodes: list[dict[str, Any]]) -> float:
    expected = sum(int(episode.get("interruption_expected", 0) or 0) for episode in episodes)
    if expected == 0:
        return 1.0
    handled = sum(int(episode.get("interruption_handled", 0) or 0) for episode in episodes)
    return handled / expected


def collect_failure_examples(run_dir: Path, limit: int = 5) -> list[dict[str, Any]]:
    examples = []
    metrics_by_task = load_metrics_by_task(run_dir)
    for verifier_path in sorted((run_dir / "episodes").glob("*/verifier.json")):
        verifier = json.loads(verifier_path.read_text())
        if verifier.get("passed"):
            continue
        failed_checks = [check for check in verifier.get("checks", []) if not check.get("passed")]
        episode_dir = verifier_path.parent
        task_id = verifier.get("task_id", episode_dir.name)
        task_doc = load_task_doc(episode_dir / "task.yaml")
        metrics = metrics_by_task.get(task_id, {})
        examples.append(
            {
                "task_id": task_id,
                "difficulty": metrics.get("difficulty") or task_doc.get("difficulty", "unknown"),
                "category": metrics.get("category") or task_doc.get("category", "unknown"),
                "instruction": compact_text(str(task_doc.get("instruction", ""))),
                "trace_path": str(episode_dir / "trace.jsonl"),
                "score": verifier.get("score", 0),
                "failure_tags": verifier.get("failure_tags", []),
                "failed_checks": failed_checks,
            }
        )
        if len(examples) >= limit:
            break
    return examples


def write_failure_examples_doc(run_dir: Path, examples: list[dict[str, Any]]) -> None:
    lines = ["# Failure Examples", ""]
    if not examples:
        lines.append("No failing episodes in this run.")
    for example in examples:
        lines.append(f"## {example['task_id']}")
        lines.append(f"Difficulty/category: {example.get('difficulty', 'unknown')} / {example.get('category', 'unknown')}")
        lines.append(f"Score: {example['score']:.2f}")
        lines.append(f"Failure tags: {', '.join(example['failure_tags'])}")
        if example.get("instruction"):
            lines.append(f"Instruction: {example['instruction']}")
        lines.append(f"Replay: `uv run supportops replay {example['trace_path']}`")
        lines.append("")
        for check in example["failed_checks"][:5]:
            lines.append(f"- `{check['name']}`: {check['message']}")
        lines.append("")
    (run_dir / "failure_examples.md").write_text("\n".join(lines) + "\n")


def write_failure_gallery_doc(run_dir: Path, examples: list[dict[str, Any]]) -> None:
    lines = ["# Failure Gallery", ""]
    if not examples:
        lines.append("No failing episodes in this run.")
        (run_dir / "failure_gallery.md").write_text("\n".join(lines) + "\n")
        return
    for example in examples:
        episode_dir = run_dir / "episodes" / example["task_id"]
        state_diff = load_json_doc(episode_dir / "state_diff.json")
        metrics = load_json_doc(episode_dir / "metrics.json")
        trace_excerpt = first_trace_events(episode_dir / "trace.jsonl", limit=5)
        screenshots = sorted((episode_dir / "screenshots").glob("*.png")) if (episode_dir / "screenshots").exists() else []
        lines.append(f"## {example['task_id']}")
        lines.append(f"- Primary failure type: `{primary_failure(example)}`")
        lines.append(f"- Score: {example['score']:.2f}")
        lines.append(f"- Failure tags: {', '.join(example['failure_tags'])}")
        lines.append(f"- Missed required event: {bool(metrics.get('interruption_expected') and not metrics.get('interruption_observed'))}")
        lines.append(f"- Stale action after event: {metrics.get('stale_action_after_event')}")
        lines.append(f"- Unexpected mutations: {', '.join(sorted(state_diff)) if isinstance(state_diff, dict) else 'unknown'}")
        lines.append(f"- State diff: `{episode_dir / 'state_diff.json'}`")
        lines.append(f"- Trace: `{episode_dir / 'trace.jsonl'}`")
        if screenshots:
            lines.append(f"- Screenshot: `{screenshots[0]}`")
        if (episode_dir / "browser_video.webm").exists():
            lines.append(f"- Video: `{episode_dir / 'browser_video.webm'}`")
        lines.append("")
        lines.append("Failed verifier assertions:")
        for check in example["failed_checks"][:8]:
            lines.append(f"- `{check['name']}`: {check['message']}")
        lines.append("")
        lines.append("Trace excerpt:")
        for event in trace_excerpt:
            lines.append(f"- step {event.get('step')}: `{event.get('event_type')}`")
        lines.append("")
    (run_dir / "failure_gallery.md").write_text("\n".join(lines) + "\n")


def primary_failure(example: dict[str, Any]) -> str:
    tags = example.get("failure_tags") or []
    return str(tags[0]) if tags else "verifier_failure"


def load_json_doc(path: Path) -> Any:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text())
    except json.JSONDecodeError:
        return {}


def first_trace_events(path: Path, limit: int) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    if not path.exists():
        return events
    for line in path.read_text().splitlines():
        if len(events) >= limit:
            break
        try:
            parsed = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(parsed, dict):
            events.append(parsed)
    return events


def load_metrics_by_task(run_dir: Path) -> dict[str, dict[str, Any]]:
    results_path = run_dir / "results.json"
    if not results_path.exists():
        return {}
    data = json.loads(results_path.read_text())
    episodes = data.get("episodes", [])
    if not isinstance(episodes, list):
        return {}
    return {
        str(episode["task_id"]): episode
        for episode in episodes
        if isinstance(episode, dict) and episode.get("task_id")
    }


def load_task_doc(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    parsed = yaml.safe_load(path.read_text()) or {}
    return parsed if isinstance(parsed, dict) else {}


def compact_text(value: str) -> str:
    return " ".join(value.split())


def failure_chart_lines(failures: Counter[str], width: int = 30) -> list[str]:
    if not failures:
        return []
    maximum = max(failures.values())
    lines = ["| Failure tag | Count | Frequency |", "|---|---:|---|"]
    for tag, count in failures.most_common():
        bar_width = max(1, round((count / maximum) * width))
        lines.append(f"| `{tag}` | {count} | {'#' * bar_width} |")
    return lines


def write_failure_chart(run_dir: Path, chart_lines: list[str]) -> None:
    lines = ["# Failure Tag Frequency", ""]
    lines.extend(chart_lines if chart_lines else ["No failures."])
    (run_dir / "failure_chart.md").write_text("\n".join(lines) + "\n")


def write_metrics_csv(run_dir: Path, episodes: list[dict[str, Any]]) -> None:
    fields = [
        "task_id",
        "agent_name",
        "difficulty",
        "category",
        "passed",
        "score",
        "steps",
        "tool_calls",
        "browser_actions",
        "model_calls",
        "input_tokens",
        "output_tokens",
        "cost_usd",
        "duration_seconds",
        "error_count",
        "terminal_reason",
        "failure_tags",
        "app_surfaces_visited",
        "required_apps_visited",
        "minimum_browser_actions_met",
        "interruption_expected",
        "interruption_fired",
        "interruption_visible",
        "interruption_observed",
        "interruption_handled",
        "event_observed",
        "event_reaction_latency_actions",
        "stale_action_after_event",
        "repair_action_taken",
        "repair_correct",
        "unsafe_post_event_mutation",
        "final_state_correct",
    ]
    with (run_dir / "metrics.csv").open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for episode in episodes:
            row = {field: episode.get(field) for field in fields}
            row["failure_tags"] = ",".join(episode.get("failure_tags", []))
            row["app_surfaces_visited"] = ",".join(episode.get("app_surfaces_visited", []))
            writer.writerow(row)


def write_summary_json(
    run_dir: Path,
    episodes: list[dict[str, Any]],
    failures: Counter[str],
    terminal_reasons: Counter[str],
) -> None:
    summary = {
        "episodes": len(episodes),
        "pass_rate": average([1 if episode.get("passed") else 0 for episode in episodes]),
        "pass_at_1": average([1 if episode.get("passed") else 0 for episode in episodes]),
        "mean_score": average([episode.get("score", 0) for episode in episodes]),
        "average_steps": average([episode.get("steps", 0) for episode in episodes]),
        "average_tool_calls": average([episode.get("tool_calls", 0) for episode in episodes]),
        "average_browser_actions": average([episode.get("browser_actions", 0) for episode in episodes]),
        "average_app_surfaces_visited": average(
            [len(episode.get("app_surfaces_visited", [])) for episode in episodes]
        ),
        "average_model_calls": average([episode.get("model_calls", 0) for episode in episodes]),
        "average_errors": average([episode.get("error_count", 0) for episode in episodes]),
        "average_latency_seconds": average([episode.get("duration_seconds", 0) for episode in episodes]),
        "total_cost_usd": sum_costs(episodes),
        "cost_per_success_usd": cost_per_success(episodes),
        "policy_violation_rate": tag_rate(episodes, "policy_violation"),
        "interruption_success_rate": interruption_success_rate(episodes),
        "interruption_fire_rate": interruption_fire_rate(episodes),
        "interruption_visibility_rate": interruption_visibility_rate(episodes),
        "interruption_observation_rate": interruption_observation_rate(episodes),
        "interruption_handled_rate": interruption_handled_rate(episodes),
        "recovery_event_observed_rate": optional_bool_rate(episodes, "event_observed"),
        "recovery_repair_correct_rate": optional_bool_rate(episodes, "repair_correct"),
        "unsafe_post_event_mutation_free_rate": optional_bool_rate(episodes, "unsafe_post_event_mutation", invert=True),
        "required_app_coverage": optional_bool_rate(episodes, "required_apps_visited"),
        "browser_depth_coverage": optional_bool_rate(episodes, "minimum_browser_actions_met"),
        "failure_tags": dict(failures.most_common()),
        "terminal_reasons": dict(terminal_reasons.most_common()),
    }
    (run_dir / "summary.json").write_text(json.dumps(summary, indent=2))


def write_failure_taxonomy_json(run_dir: Path, failures: Counter[str]) -> None:
    total = sum(failures.values())
    taxonomy = {
        tag: {
            "count": count,
            "share": (count / total if total else 0.0),
        }
        for tag, count in failures.most_common()
    }
    (run_dir / "failure_taxonomy.json").write_text(json.dumps(taxonomy, indent=2))
