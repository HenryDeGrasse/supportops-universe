import json
from copy import deepcopy
from pathlib import Path
from typing import Any

from supportops.runner.eval import run_suite


VOLATILE_KEYS = {
    "created_at",
    "updated_at",
    "decided_at",
    "effective_at",
    "timestamp",
    "duration_seconds",
    "cost_usd",
}

VOLATILE_METRIC_KEYS = {
    "duration_seconds",
    "cost_usd",
}


def replay_determinism(suite: str, runs: int, agent: str = "oracle-tool") -> dict[str, Any]:
    if runs < 2:
        raise ValueError("determinism replay requires at least 2 runs")
    run_dirs = [run_suite(suite, agent) for _ in range(runs)]
    fingerprints = [run_fingerprint(run_dir) for run_dir in run_dirs]
    baseline = fingerprints[0]
    mismatches = []
    for index, fingerprint in enumerate(fingerprints[1:], start=2):
        if fingerprint != baseline:
            mismatches.extend(compare_fingerprints(baseline, fingerprint, index))
    return {
        "suite": suite,
        "agent": agent,
        "runs": runs,
        "run_dirs": [str(path) for path in run_dirs],
        "passed": not mismatches,
        "mismatches": mismatches,
    }


def run_fingerprint(run_dir: Path) -> dict[str, Any]:
    episodes_dir = run_dir / "episodes"
    payload: dict[str, Any] = {}
    for episode_dir in sorted(path for path in episodes_dir.iterdir() if path.is_dir()):
        payload[episode_dir.name] = {
            "task_spec": canonical_text(episode_dir / "task.yaml"),
            "initial_state": canonical_json_file(episode_dir / "initial_state.json"),
            "final_state": canonical_json_file(episode_dir / "final_state.json"),
            "verifier": canonical_json_file(episode_dir / "verifier.json"),
            "metrics": canonical_metrics(episode_dir / "metrics.json"),
        }
    return payload


def compare_fingerprints(baseline: dict[str, Any], candidate: dict[str, Any], run_index: int) -> list[str]:
    mismatches = []
    baseline_tasks = set(baseline)
    candidate_tasks = set(candidate)
    for task_id in sorted(baseline_tasks ^ candidate_tasks):
        mismatches.append(f"run {run_index}: task set mismatch for {task_id}")
    for task_id in sorted(baseline_tasks & candidate_tasks):
        for field in ("task_spec", "initial_state", "final_state", "verifier", "metrics"):
            if baseline[task_id][field] != candidate[task_id][field]:
                mismatches.append(f"run {run_index}: {task_id} {field} mismatch")
    return mismatches


def canonical_text(path: Path) -> str:
    return path.read_text()


def canonical_json_file(path: Path) -> Any:
    return canonicalize(json.loads(path.read_text()))


def canonical_metrics(path: Path) -> Any:
    payload = json.loads(path.read_text())
    for key in VOLATILE_METRIC_KEYS:
        payload.pop(key, None)
    return canonicalize(payload)


def canonicalize(value: Any) -> Any:
    copied = deepcopy(value)
    return strip_volatile(copied)


def strip_volatile(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            key: strip_volatile(item)
            for key, item in sorted(value.items())
            if key not in VOLATILE_KEYS
        }
    if isinstance(value, list):
        return [strip_volatile(item) for item in value]
    return value
