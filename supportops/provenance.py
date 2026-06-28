import hashlib
import json
import subprocess
from pathlib import Path
from typing import Any

from supportops import __version__

BENCHMARK_VERSION = "supportops-research-preview-local"


def stable_hash(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def stable_json_hash(value: Any) -> str:
    return stable_hash(json.dumps(value, sort_keys=True, separators=(",", ":"), default=str))


def file_hash(path: Path) -> str | None:
    if not path.exists():
        return None
    return stable_hash(path.read_text())


def suite_manifest_hash(suite: str) -> str | None:
    suite_path = Path(__file__).parent / "tasks" / "suites" / f"{suite}.yaml"
    return file_hash(suite_path)


def git_commit() -> str | None:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            check=False,
            timeout=2,
        )
    except Exception:
        return None
    return result.stdout.strip() if result.returncode == 0 else None


def base_run_provenance() -> dict[str, Any]:
    return {
        "benchmark_version": BENCHMARK_VERSION,
        "software_version": __version__,
        "git_commit": git_commit(),
        "suite_manifest_hash": None,
        "task_spec_hash": None,
        "seed_hash": None,
        "initial_state_hash": None,
        "verifier_hash": None,
        "policy_graph_hash": None,
        "agent_config_hash": None,
        "prompt_hash": None,
        "model_id": None,
        "temperature": None,
        "max_steps": None,
        "tool_browser_mode": None,
        "timestamp": None,
    }


def episode_hash_payload(
    *,
    task_yaml: str,
    seed: int,
    initial_state_json: str,
    verifier: str,
    policy_graph_json: str,
    agent_name: str,
    max_steps: int,
    suite_hash: str | None,
    mode: str,
) -> dict[str, Any]:
    return {
        **base_run_provenance(),
        "suite_manifest_hash": suite_hash,
        "task_spec_hash": stable_hash(task_yaml),
        "seed_hash": stable_hash(str(seed)),
        "initial_state_hash": stable_hash(initial_state_json),
        "verifier_hash": stable_hash(verifier),
        "policy_graph_hash": stable_hash(policy_graph_json),
        "agent_name": agent_name,
        "max_steps": max_steps,
        "tool_browser_mode": mode,
    }
