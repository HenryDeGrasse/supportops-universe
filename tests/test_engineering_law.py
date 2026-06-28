import ast
import json
from pathlib import Path

from typer.testing import CliRunner

from supportops import cli
from supportops.artifacts import validate_artifacts
from supportops.determinism import replay_determinism
from supportops.runner.eval import run_suite


def test_replay_determinism_smoke_suite() -> None:
    report = replay_determinism("smoke_5", runs=2, agent="oracle-tool")

    assert report["passed"] is True
    assert report["mismatches"] == []


def test_validate_artifacts_accepts_fresh_run() -> None:
    run_dir = run_suite("smoke_5", "oracle-tool")

    assert validate_artifacts(run_dir) == []


def test_validate_artifacts_cli_accepts_fresh_run() -> None:
    run_dir = run_suite("smoke_5", "oracle-tool")
    result = CliRunner().invoke(cli.app, ["validate-artifacts", str(run_dir)])

    assert result.exit_code == 0
    assert "PASS artifact validation" in result.stdout


def test_replay_determinism_cli_writes_report() -> None:
    result = CliRunner().invoke(
        cli.app,
        ["replay-determinism", "--suite", "smoke_5", "--runs", "2", "--agent", "oracle-tool"],
    )

    assert result.exit_code == 0
    assert "Determinism report:" in result.stdout


def test_domain_layer_has_no_infrastructure_imports() -> None:
    forbidden = {"fastapi", "playwright", "openai", "requests", "uvicorn"}
    offenders = []
    for path in sorted(Path("supportops/domain").glob("*.py")):
        tree = ast.parse(path.read_text())
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name.split(".")[0] in forbidden:
                        offenders.append(f"{path}:{alias.name}")
            elif isinstance(node, ast.ImportFrom) and node.module:
                if node.module.split(".")[0] in forbidden:
                    offenders.append(f"{path}:{node.module}")

    assert offenders == []


def test_fresh_run_records_full_provenance() -> None:
    run_dir = run_suite("smoke_5", "oracle-tool")
    config = json.loads((run_dir / "config.json").read_text())
    hashes = json.loads((run_dir / "episodes" / "refund_easy_001" / "hashes.json").read_text())

    required = {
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
    }
    assert required <= set(config)
    assert required <= set(hashes)
