import json
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ValidationError

from supportops.domain.models import WorldState
from supportops.runner.schema import EpisodeMetrics
from supportops.tasks.schema import load_task
from supportops.traces.schema import TraceEvent
from supportops.verifiers.schema import VerifierResult


REQUIRED_RUN_ARTIFACTS = (
    "config.json",
    "results.json",
    "summary.json",
    "metrics.csv",
    "report.md",
    "failure_examples.md",
    "failure_gallery.md",
    "failure_chart.md",
    "failure_taxonomy.json",
)

REQUIRED_EPISODE_ARTIFACTS = (
    "task.yaml",
    "initial_state.json",
    "final_state.json",
    "state_diff.json",
    "verifier.json",
    "metrics.json",
    "trace.jsonl",
    "hashes.json",
)

REQUIRED_HASH_FIELDS = (
    "benchmark_version",
    "software_version",
    "git_commit",
    "suite_manifest_hash",
    "task_spec_hash",
    "seed_hash",
    "initial_state_hash",
    "verifier_hash",
    "policy_graph_hash",
    "agent_config_hash",
    "prompt_hash",
    "model_id",
    "temperature",
    "max_steps",
    "tool_browser_mode",
    "timestamp",
)


def validate_artifacts(run_dir: Path) -> list[str]:
    errors: list[str] = []
    if not run_dir.exists():
        return [f"run directory does not exist: {run_dir}"]
    for artifact in REQUIRED_RUN_ARTIFACTS:
        errors.extend(require_nonempty(run_dir / artifact))
    config = read_json(run_dir / "config.json", errors)
    if isinstance(config, dict):
        for field in REQUIRED_HASH_FIELDS:
            if field not in config:
                errors.append(f"config.json missing provenance field: {field}")
    results = read_json(run_dir / "results.json", errors)
    task_ids = []
    if isinstance(results, dict):
        episodes = results.get("episodes")
        if not isinstance(episodes, list):
            errors.append("results.json episodes must be a list")
        else:
            for episode in episodes:
                if isinstance(episode, dict) and isinstance(episode.get("task_id"), str):
                    task_ids.append(episode["task_id"])
                else:
                    errors.append("results.json contains an episode without task_id")
    episodes_dir = run_dir / "episodes"
    if not episodes_dir.exists():
        errors.append("missing episodes directory")
        return errors
    for task_id in task_ids:
        errors.extend(validate_episode_artifacts(episodes_dir / task_id))
    return errors


def validate_episode_artifacts(episode_dir: Path) -> list[str]:
    errors: list[str] = []
    for artifact in REQUIRED_EPISODE_ARTIFACTS:
        errors.extend(require_nonempty(episode_dir / artifact))
    if errors:
        return errors
    try:
        load_task(str(episode_dir / "task.yaml"))
    except Exception as exc:
        errors.append(f"{episode_dir.name}: invalid task.yaml: {exc}")
    validate_model_file(episode_dir / "initial_state.json", WorldState, errors)
    validate_model_file(episode_dir / "final_state.json", WorldState, errors)
    validate_model_file(episode_dir / "verifier.json", VerifierResult, errors)
    validate_model_file(episode_dir / "metrics.json", EpisodeMetrics, errors)
    hashes = read_json(episode_dir / "hashes.json", errors)
    if isinstance(hashes, dict):
        for field in REQUIRED_HASH_FIELDS:
            if field not in hashes:
                errors.append(f"{episode_dir.name}: hashes.json missing field: {field}")
    validate_trace_file(episode_dir / "trace.jsonl", errors)
    state_diff = read_json(episode_dir / "state_diff.json", errors)
    if not isinstance(state_diff, dict):
        errors.append(f"{episode_dir.name}: state_diff.json must be an object")
    return errors


def validate_trace_file(path: Path, errors: list[str]) -> None:
    if not path.exists():
        return
    for line_number, line in enumerate(path.read_text().splitlines(), start=1):
        if not line.strip():
            continue
        try:
            TraceEvent.model_validate_json(line)
        except ValidationError as exc:
            errors.append(f"{path.parent.name}: trace.jsonl line {line_number} invalid: {exc.errors()[0]['msg']}")
        except ValueError as exc:
            errors.append(f"{path.parent.name}: trace.jsonl line {line_number} invalid JSON: {exc}")


def validate_model_file(path: Path, model: type[BaseModel], errors: list[str]) -> None:
    try:
        model.model_validate_json(path.read_text())
    except ValidationError as exc:
        errors.append(f"{path.parent.name}: {path.name} invalid: {exc.errors()[0]['msg']}")
    except ValueError as exc:
        errors.append(f"{path.parent.name}: {path.name} invalid JSON: {exc}")


def require_nonempty(path: Path) -> list[str]:
    if not path.exists():
        return [f"missing artifact: {path}"]
    if path.is_file() and path.stat().st_size == 0:
        return [f"empty artifact: {path}"]
    return []


def read_json(path: Path, errors: list[str]) -> Any:
    if not path.exists():
        return None
    try:
        return json.loads(path.read_text())
    except json.JSONDecodeError as exc:
        errors.append(f"{path.name} invalid JSON: {exc.msg}")
        return None
