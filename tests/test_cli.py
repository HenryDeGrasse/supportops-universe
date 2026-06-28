import json
import zipfile
from pathlib import Path
from types import SimpleNamespace

from typer.testing import CliRunner

from supportops import cli
from supportops.config import Settings
from supportops.reports.generate import generate_report
from supportops.seeds.base import build_world
from supportops.tasks.loader import get_task


def write_run(tmp_path, *, passed: bool = True, model_calls: int = 1, agent_name: str = "react-browser"):
    run_dir = tmp_path / "run"
    episode_dir = run_dir / "episodes" / "refund_easy_001"
    (episode_dir / "screenshots").mkdir(parents=True)
    task = get_task("refund_easy_001")
    world = build_world(task.seed, task.initial_state.scenario, task.task_id)
    (run_dir / "config.json").write_text(
        json.dumps({"mode": "single", "agent_name": agent_name, "task_ids": ["refund_easy_001"]})
    )
    trace_events = [
        trace_event("observation", {"text": "Inbox loaded"}),
        trace_event("browser_action", {"action": {"type": "click"}}),
    ]
    if model_calls:
        trace_events.extend(
            [
                trace_event("model_call", {"model": "gpt-5-mini"}),
                trace_event("model_response", {"action": {"type": "click"}}),
            ]
        )
    (episode_dir / "trace.jsonl").write_text("\n".join(json.dumps(event) for event in trace_events) + "\n")
    task_path = Path(__file__).resolve().parents[1] / "supportops" / "tasks" / "specs" / "refund_easy_001.yaml"
    (episode_dir / "task.yaml").write_text(task_path.read_text())
    (episode_dir / "initial_state.json").write_text(world.model_dump_json(indent=2))
    (episode_dir / "final_state.json").write_text(world.model_dump_json(indent=2))
    (episode_dir / "state_diff.json").write_text("{}\n")
    failure_tags = [] if passed else ["failed_to_update_ticket"]
    score = 1.0 if passed else 0.0
    (episode_dir / "verifier.json").write_text(
        json.dumps({"task_id": "refund_easy_001", "passed": passed, "score": score, "failure_tags": failure_tags, "checks": []})
        + "\n"
    )
    metrics = {
        "task_id": "refund_easy_001",
        "agent_name": agent_name,
        "difficulty": "easy",
        "category": "simple_policy_lookup",
        "passed": passed,
        "score": score,
        "steps": 1,
        "tool_calls": 0,
        "browser_actions": 1,
        "model_calls": model_calls,
        "input_tokens": None,
        "output_tokens": None,
        "cost_usd": 0.0,
        "duration_seconds": 0.01,
        "error_count": 0,
        "terminal_reason": "finish" if passed else "failed",
        "failure_tags": failure_tags,
    }
    (episode_dir / "metrics.json").write_text(
        json.dumps(metrics) + "\n"
    )
    with zipfile.ZipFile(episode_dir / "browser_trace.zip", "w") as archive:
        archive.writestr("trace.trace", "{}")
    (episode_dir / "browser_video.webm").write_bytes(b"\x1a\x45\xdf\xa3webm")
    (episode_dir / "screenshots" / "step_001.png").write_bytes(b"\x89PNG\r\n\x1a\npng")
    (run_dir / "results.json").write_text(
        json.dumps({"episodes": [metrics], "pass_rate": 1.0 if passed else 0.0})
    )
    generate_report(run_dir)
    return run_dir


def write_empty_browser_artifacts(run_dir) -> None:
    episode_dir = run_dir / "episodes" / "refund_easy_001"
    (episode_dir / "trace.jsonl").write_text("")
    (episode_dir / "browser_trace.zip").write_bytes(b"")
    (episode_dir / "browser_video.webm").write_bytes(b"")
    (episode_dir / "screenshots" / "step_001.png").write_bytes(b"")


def trace_event(event_type: str, payload: dict, *, step: int = 1, episode_id: str = "refund_easy_001") -> dict:
    return {"episode_id": episode_id, "step": step, "event_type": event_type, "payload": payload}


def test_doctor_reports_chromium_readiness(monkeypatch) -> None:
    monkeypatch.setattr(cli, "playwright_chromium_ready", lambda: True)
    monkeypatch.setattr(cli, "has_openai_api_key", lambda: True)
    result = CliRunner().invoke(cli.app, ["doctor"])
    assert result.exit_code == 0
    assert "PASS playwright_chromium" in result.stdout


def test_doctor_warns_when_chromium_missing(monkeypatch) -> None:
    monkeypatch.setattr(cli, "playwright_chromium_ready", lambda: False)
    result = CliRunner().invoke(cli.app, ["doctor"])
    assert result.exit_code == 0
    assert "WARN playwright_chromium" in result.stdout
    assert "uv run playwright install chromium" in result.stdout


def test_doctor_strict_exits_nonzero_when_required_key_missing(monkeypatch) -> None:
    monkeypatch.setattr(cli, "playwright_chromium_ready", lambda: True)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("SUPPORTOPS_OPENAI_API_KEY", raising=False)
    monkeypatch.setenv("OPENROUTER_API_KEY", "<replace-me>")
    monkeypatch.setattr(cli, "has_openai_api_key", lambda: False)

    result = CliRunner().invoke(cli.app, ["doctor", "--strict"])

    assert result.exit_code == 1
    assert "WARN openai_key" in result.stdout


def test_doctor_strict_exits_nonzero_when_suite_invalid(monkeypatch) -> None:
    monkeypatch.setattr(cli, "playwright_chromium_ready", lambda: True)
    monkeypatch.setattr(cli, "validate_suite", lambda suite: SimpleNamespace(passed=False))
    monkeypatch.setattr(cli, "has_openai_api_key", lambda: True)

    result = CliRunner().invoke(cli.app, ["doctor", "--strict"])

    assert result.exit_code == 1
    assert "WARN support_v0_valid" in result.stdout
    assert "validate-suite" in result.stdout
    assert "--suite support_v0" in result.stdout


def test_doctor_strict_exits_nonzero_when_base_urls_are_malformed(monkeypatch) -> None:
    monkeypatch.setattr(cli, "playwright_chromium_ready", lambda: True)
    monkeypatch.setattr(cli, "has_openai_api_key", lambda: True)
    monkeypatch.setattr(cli.settings, "api_base", "api-base")
    monkeypatch.setattr(cli.settings, "web_base", "web-base")

    result = CliRunner().invoke(cli.app, ["doctor", "--strict"])

    assert result.exit_code == 1
    assert "WARN api_base_url" in result.stdout
    assert "WARN web_base_url" in result.stdout
    assert "SUPPORTOPS_API_BASE must be an absolute http(s) URL" in result.stdout
    assert "SUPPORTOPS_WEB_BASE must be an absolute http(s) URL" in result.stdout


def test_doctor_can_include_docker_readiness(monkeypatch) -> None:
    monkeypatch.setattr(cli, "playwright_chromium_ready", lambda: True)
    monkeypatch.setattr(cli, "docker_daemon_ready", lambda: False)
    monkeypatch.setattr(cli, "has_openai_api_key", lambda: True)

    result = CliRunner().invoke(cli.app, ["doctor", "--include-docker"])

    assert result.exit_code == 0
    assert "WARN docker_daemon" in result.stdout
    assert "start Docker Desktop or OrbStack" in result.stdout


def test_acceptance_status_json_reports_keyed_readiness(monkeypatch) -> None:
    monkeypatch.setattr(cli, "playwright_chromium_ready", lambda: True)
    monkeypatch.setattr(cli, "has_openai_api_key", lambda: True)

    result = CliRunner().invoke(cli.app, ["acceptance-status", "--json"])

    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert payload["ready_for_local_check"] is True
    assert payload["ready_for_keyed_browser"] is True
    assert payload["local_checks"]["api_base_url"] is True
    assert payload["local_checks"]["web_base_url"] is True
    assert payload["local_checks"]["smoke_5_tasks"] is True
    assert payload["local_checks"]["smoke_5_valid"] is True
    assert payload["local_checks"]["pilot_15_tasks"] is True
    assert payload["local_checks"]["pilot_15_valid"] is True
    assert payload["local_checks"]["deep_10_tasks"] is True
    assert payload["local_checks"]["deep_10_valid"] is True
    assert payload["model"] == "gpt-5-mini"
    assert payload["env_file"]["exists"] is True
    assert payload["env_file"]["expected_keys_present"] is True
    assert payload["env_file"]["missing_keys"] == []
    assert payload["missing_preconditions"] == []
    assert "scripts/final_acceptance.sh smoke refund_easy_001" in payload["return_commands"]
    assert "scripts/final_acceptance.sh all support_v0" in payload["return_commands"]


def test_acceptance_status_strict_keyed_fails_without_key(monkeypatch) -> None:
    monkeypatch.setattr(cli, "playwright_chromium_ready", lambda: True)
    monkeypatch.setattr(cli, "has_openai_api_key", lambda: False)

    result = CliRunner().invoke(cli.app, ["acceptance-status", "--strict-keyed"])

    assert result.exit_code == 1
    assert "Keyed browser acceptance: needs model key" in result.stdout


def test_acceptance_status_rejects_placeholder_key(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(cli, "playwright_chromium_ready", lambda: True)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("SUPPORTOPS_OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".env").write_text(
        "OPENAI_API_KEY=...\nSUPPORTOPS_OPENAI_API_KEY=<replace-me>\nOPENROUTER_API_KEY=<replace-me>\n"
    )

    result = CliRunner().invoke(cli.app, ["acceptance-status", "--json"])

    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert payload["openai_key"] is False
    assert payload["env_file"]["exists"] is True
    assert payload["env_file"]["expected_keys_present"] is False
    assert "SUPPORTOPS_MODEL" in payload["env_file"]["missing_keys"]
    assert payload["ready_for_keyed_browser"] is False
    assert payload["missing_preconditions"] == [
        "Add missing .env key(s): SUPPORTOPS_MODEL, SUPPORTOPS_DATABASE_URL, SUPPORTOPS_API_BASE, SUPPORTOPS_WEB_BASE, VITE_API_BASE, VITE_PROXY_API_TARGET, SUPPORTOPS_INPUT_COST_PER_MILLION_TOKENS, SUPPORTOPS_OUTPUT_COST_PER_MILLION_TOKENS",
        "Set OPENAI_API_KEY, SUPPORTOPS_OPENAI_API_KEY, or OPENROUTER_API_KEY in .env"
    ]


def test_acceptance_status_reports_missing_env_file_without_breaking_local_readiness(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(cli, "playwright_chromium_ready", lambda: True)
    monkeypatch.setattr(cli, "has_openai_api_key", lambda: True)
    monkeypatch.chdir(tmp_path)

    result = CliRunner().invoke(cli.app, ["acceptance-status", "--json"])

    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert payload["ready_for_local_check"] is True
    assert payload["env_file"] == {
        "path": ".env",
        "exists": False,
        "expected_keys_present": False,
        "missing_keys": list(cli.EXPECTED_ENV_KEYS),
    }
    assert payload["ready_for_keyed_browser"] is False
    assert "Create .env from .env.example" in payload["missing_preconditions"]


def test_acceptance_status_strict_keyed_requires_env_file_even_with_process_key(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(cli, "playwright_chromium_ready", lambda: True)
    monkeypatch.setattr(cli, "has_openai_api_key", lambda: True)
    monkeypatch.chdir(tmp_path)

    result = CliRunner().invoke(cli.app, ["acceptance-status", "--strict-keyed"])

    assert result.exit_code == 1
    assert ".env file: missing" in result.stdout
    assert "Create .env from .env.example" in result.stdout


def test_acceptance_status_strict_env_passes_with_complete_env(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(cli, "playwright_chromium_ready", lambda: True)
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".env").write_text("\n".join(f"{key}=" for key in cli.EXPECTED_ENV_KEYS) + "\n")

    result = CliRunner().invoke(cli.app, ["acceptance-status", "--strict-env"])

    assert result.exit_code == 0
    assert ".env file: ready" in result.stdout


def test_acceptance_status_strict_env_fails_when_env_incomplete(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(cli, "playwright_chromium_ready", lambda: True)
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".env").write_text("OPENAI_API_KEY=\n")

    result = CliRunner().invoke(cli.app, ["acceptance-status", "--strict-env"])

    assert result.exit_code == 1
    assert ".env file: missing keys:" in result.stdout


def test_doctor_strict_rejects_placeholder_key(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(cli, "playwright_chromium_ready", lambda: True)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("SUPPORTOPS_OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".env").write_text("OPENAI_API_KEY=your_api_key_here\n")

    result = CliRunner().invoke(cli.app, ["doctor", "--strict"])

    assert result.exit_code == 1
    assert "WARN openai_key" in result.stdout


def test_acceptance_status_include_docker_reports_docker_smoke_command(monkeypatch) -> None:
    monkeypatch.setattr(cli, "playwright_chromium_ready", lambda: True)
    monkeypatch.setattr(cli, "has_openai_api_key", lambda: True)
    monkeypatch.setattr(cli, "docker_daemon_ready", lambda: True)

    result = CliRunner().invoke(cli.app, ["acceptance-status", "--include-docker", "--json"])

    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert payload["ready_for_docker"] is True
    assert "scripts/run_docker_smoke.sh" in payload["return_commands"]
    assert payload["missing_preconditions"] == []


def test_acceptance_status_reports_missing_docker_precondition(monkeypatch) -> None:
    monkeypatch.setattr(cli, "playwright_chromium_ready", lambda: True)
    monkeypatch.setattr(cli, "has_openai_api_key", lambda: True)
    monkeypatch.setattr(cli, "docker_daemon_ready", lambda: False)

    result = CliRunner().invoke(cli.app, ["acceptance-status", "--include-docker", "--json"])

    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert payload["ready_for_docker"] is False
    assert payload["missing_preconditions"] == [
        "Start Docker Desktop or OrbStack and fix Docker checks: docker_daemon"
    ]


def test_acceptance_status_text_prints_missing_preconditions(monkeypatch) -> None:
    monkeypatch.setattr(cli, "playwright_chromium_ready", lambda: True)
    monkeypatch.setattr(cli, "has_openai_api_key", lambda: False)

    result = CliRunner().invoke(cli.app, ["acceptance-status"])

    assert result.exit_code == 0
    assert "Missing preconditions:" in result.stdout
    assert "Set OPENAI_API_KEY, SUPPORTOPS_OPENAI_API_KEY, or OPENROUTER_API_KEY in .env" in result.stdout


def test_acceptance_status_text_reports_env_file_readiness(monkeypatch) -> None:
    monkeypatch.setattr(cli, "playwright_chromium_ready", lambda: True)
    monkeypatch.setattr(cli, "has_openai_api_key", lambda: False)

    result = CliRunner().invoke(cli.app, ["acceptance-status"])

    assert result.exit_code == 0
    assert ".env file: ready" in result.stdout


def test_acceptance_status_text_reports_missing_env_keys(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(cli, "playwright_chromium_ready", lambda: True)
    monkeypatch.setattr(cli, "has_openai_api_key", lambda: False)
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".env").write_text("OPENAI_API_KEY=\n")

    result = CliRunner().invoke(cli.app, ["acceptance-status"])

    assert result.exit_code == 0
    assert ".env file: missing keys:" in result.stdout
    assert "SUPPORTOPS_MODEL" in result.stdout


def test_acceptance_status_docker_readiness_does_not_require_host_playwright(monkeypatch) -> None:
    monkeypatch.setattr(cli, "playwright_chromium_ready", lambda: False)
    monkeypatch.setattr(cli, "docker_daemon_ready", lambda: True)

    result = CliRunner().invoke(cli.app, ["acceptance-status", "--include-docker", "--json"])

    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert payload["ready_for_local_check"] is False
    assert payload["docker_checks"]["support_v0_valid"] is True
    assert payload["docker_checks"]["smoke_5_valid"] is True
    assert payload["docker_checks"]["pilot_15_valid"] is True
    assert payload["docker_checks"]["deep_10_valid"] is True
    assert payload["ready_for_docker"] is True


def test_acceptance_status_reports_malformed_base_urls(monkeypatch) -> None:
    monkeypatch.setattr(cli, "playwright_chromium_ready", lambda: True)
    monkeypatch.setattr(cli, "has_openai_api_key", lambda: True)
    monkeypatch.setattr(cli.settings, "api_base", "api-base")
    monkeypatch.setattr(cli.settings, "web_base", "web-base")

    result = CliRunner().invoke(cli.app, ["acceptance-status", "--include-docker", "--json"])

    assert result.exit_code == 0
    payload = json.loads(result.stdout)
    assert payload["ready_for_local_check"] is False
    assert payload["local_checks"]["api_base_url"] is False
    assert payload["local_checks"]["web_base_url"] is False
    assert "Fix local readiness checks: api_base_url, web_base_url" in payload["missing_preconditions"]


def test_validate_suite_cli_reports_unknown_suite_without_traceback() -> None:
    result = CliRunner().invoke(cli.app, ["validate-suite", "--suite", "support_vO"])

    assert result.exit_code == 1
    assert "ERROR Unknown suite: support_vO" in result.stdout
    assert "Traceback" not in result.stdout


def test_run_suite_cli_reports_unknown_suite_without_traceback() -> None:
    result = CliRunner().invoke(cli.app, ["run-suite", "--suite", "support_vO", "--agent", "null"])

    assert result.exit_code == 1
    assert "ERROR Unknown suite: support_vO" in result.stdout
    assert "Traceback" not in result.stdout


def test_run_one_cli_reports_unknown_task_without_traceback() -> None:
    result = CliRunner().invoke(cli.app, ["run-one", "--task", "madeup", "--agent", "null"])

    assert result.exit_code == 1
    assert "ERROR Unknown task: madeup" in result.stdout
    assert "Traceback" not in result.stdout


def test_run_one_cli_reports_unknown_agent_without_traceback() -> None:
    result = CliRunner().invoke(cli.app, ["run-one", "--task", "refund_easy_001", "--agent", "madeup"])

    assert result.exit_code == 1
    assert "ERROR Unknown agent: madeup" in result.stdout
    assert "Known agents:" in result.stdout
    assert "Traceback" not in result.stdout


def test_run_suite_cli_reports_unknown_agent_without_traceback() -> None:
    result = CliRunner().invoke(cli.app, ["run-suite", "--suite", "smoke_5", "--agent", "madeup"])

    assert result.exit_code == 1
    assert "ERROR Unknown agent: madeup" in result.stdout
    assert "Known agents:" in result.stdout
    assert "Traceback" not in result.stdout


def test_interop_cli_outputs_parseable_json() -> None:
    browsergym_result = CliRunner().invoke(cli.app, ["export-browsergym", "--task", "refund_easy_001"])
    mcp_result = CliRunner().invoke(cli.app, ["serve-mcp"])

    assert browsergym_result.exit_code == 0
    assert json.loads(browsergym_result.stdout)["task_id"] == "refund_easy_001"
    assert mcp_result.exit_code == 0
    assert "reply_to_customer" in json.loads(mcp_result.stdout)["tools"]


def test_report_cli_reports_missing_results_without_traceback(tmp_path) -> None:
    result = CliRunner().invoke(cli.app, ["report", str(tmp_path / "missing-run")])

    assert result.exit_code == 1
    assert "ERROR Missing results.json" in result.stdout
    assert "Traceback" not in result.stdout


def test_report_cli_reports_malformed_results_without_traceback(tmp_path) -> None:
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    (run_dir / "results.json").write_text(json.dumps({"episodes": "bad", "pass_rate": 0}))

    result = CliRunner().invoke(cli.app, ["report", str(run_dir)])

    assert result.exit_code == 1
    assert "ERROR results.json episodes must be a list" in result.stdout
    assert "Traceback" not in result.stdout


def test_seed_cli_reports_unknown_task_without_traceback() -> None:
    result = CliRunner().invoke(cli.app, ["seed", "--task", "madeup"])

    assert result.exit_code == 1
    assert "ERROR Unknown task: madeup" in result.stdout
    assert "Traceback" not in result.stdout


def test_env_example_blank_optional_values_parse(tmp_path) -> None:
    env_file = tmp_path / ".env"
    env_file.write_text(
        "\n".join(
            [
                "SUPPORTOPS_MODEL=gpt-5-mini",
                "SUPPORTOPS_INPUT_COST_PER_MILLION_TOKENS=",
                "SUPPORTOPS_OUTPUT_COST_PER_MILLION_TOKENS=",
            ]
        )
    )

    settings = Settings(_env_file=env_file)

    assert settings.input_cost_per_million_tokens == 0.25
    assert settings.output_cost_per_million_tokens == 2.00


def test_assert_run_passes_with_required_browser_and_model_artifacts(tmp_path) -> None:
    run_dir = write_run(tmp_path)
    result = CliRunner().invoke(
        cli.app,
        [
            "assert-run",
            str(run_dir),
            "--min-pass-rate",
            "1.0",
            "--require-agent",
            "react-browser",
            "--require-model-calls",
            "--require-episode-artifacts",
            "--require-browser-artifacts",
        ],
    )
    assert result.exit_code == 0
    assert "PASS run assertions" in result.stdout


def test_assert_run_fails_for_missing_model_calls(tmp_path) -> None:
    run_dir = write_run(tmp_path, model_calls=0)
    result = CliRunner().invoke(
        cli.app,
        [
            "assert-run",
            str(run_dir),
            "--require-agent",
            "react-browser",
            "--require-model-calls",
            "--require-browser-artifacts",
        ],
    )
    assert result.exit_code == 1
    assert "expected at least one model call" in result.stdout


def test_assert_run_fails_for_pass_rate_mismatch(tmp_path) -> None:
    run_dir = write_run(tmp_path, passed=False)
    (run_dir / "results.json").write_text(
        json.dumps(
            {
                "episodes": [
                    {
                        "task_id": "refund_easy_001",
                        "agent_name": "react-browser",
                        "passed": False,
                        "model_calls": 1,
                    }
                ],
                "pass_rate": 1.0,
            }
        )
    )

    result = CliRunner().invoke(cli.app, ["assert-run", str(run_dir)])

    assert result.exit_code == 1
    assert "results.json pass_rate mismatch" in result.stdout


def test_assert_run_reports_invalid_results_json_without_traceback(tmp_path) -> None:
    run_dir = write_run(tmp_path)
    (run_dir / "results.json").write_text("{not-json}\n")

    result = CliRunner().invoke(cli.app, ["assert-run", str(run_dir)])

    assert result.exit_code == 1
    assert "ERROR results.json contains invalid JSON" in result.stdout
    assert "Traceback" not in result.stdout


def test_assert_run_fails_for_episode_artifact_metric_mismatch(tmp_path) -> None:
    run_dir = write_run(tmp_path)
    metrics_path = run_dir / "episodes" / "refund_easy_001" / "metrics.json"
    metrics = json.loads(metrics_path.read_text())
    metrics["agent_name"] = "oracle"
    metrics_path.write_text(json.dumps(metrics))

    result = CliRunner().invoke(
        cli.app,
        [
            "assert-run",
            str(run_dir),
            "--require-agent",
            "react-browser",
            "--require-episode-artifacts",
        ],
    )

    assert result.exit_code == 1
    assert "metrics.json agent_name mismatch" in result.stdout


def test_assert_run_fails_for_missing_run_config_when_artifacts_required(tmp_path) -> None:
    run_dir = write_run(tmp_path)
    (run_dir / "config.json").unlink()

    result = CliRunner().invoke(
        cli.app,
        [
            "assert-run",
            str(run_dir),
            "--require-episode-artifacts",
        ],
    )

    assert result.exit_code == 1
    assert "missing config.json" in result.stdout


def test_assert_run_fails_for_missing_report_artifact_when_artifacts_required(tmp_path) -> None:
    run_dir = write_run(tmp_path)
    (run_dir / "summary.json").unlink()

    result = CliRunner().invoke(
        cli.app,
        [
            "assert-run",
            str(run_dir),
            "--require-episode-artifacts",
        ],
    )

    assert result.exit_code == 1
    assert "missing summary.json" in result.stdout


def test_assert_run_fails_for_report_summary_mismatch(tmp_path) -> None:
    run_dir = write_run(tmp_path)
    summary_path = run_dir / "summary.json"
    summary = json.loads(summary_path.read_text())
    summary["episodes"] = 2
    summary_path.write_text(json.dumps(summary))

    result = CliRunner().invoke(
        cli.app,
        [
            "assert-run",
            str(run_dir),
            "--require-episode-artifacts",
        ],
    )

    assert result.exit_code == 1
    assert "summary.json episodes mismatch" in result.stdout


def test_assert_run_fails_for_metrics_csv_mismatch(tmp_path) -> None:
    run_dir = write_run(tmp_path)
    (run_dir / "metrics.csv").write_text("task_id,agent_name\nwrong,react-browser\n")

    result = CliRunner().invoke(
        cli.app,
        [
            "assert-run",
            str(run_dir),
            "--require-episode-artifacts",
        ],
    )

    assert result.exit_code == 1
    assert "metrics.csv task_id set does not match results.json episodes" in result.stdout


def test_assert_run_fails_for_corrupt_report_markdown(tmp_path) -> None:
    run_dir = write_run(tmp_path)
    (run_dir / "report.md").write_text("not a SupportOps report\n")

    result = CliRunner().invoke(
        cli.app,
        [
            "assert-run",
            str(run_dir),
            "--require-episode-artifacts",
        ],
    )

    assert result.exit_code == 1
    assert "report.md missing required section: # SupportOps Run Report" in result.stdout


def test_assert_run_fails_for_run_config_task_mismatch(tmp_path) -> None:
    run_dir = write_run(tmp_path)
    (run_dir / "config.json").write_text(
        json.dumps({"mode": "single", "agent_name": "react-browser", "task_ids": ["cancel_easy_002"]})
    )

    result = CliRunner().invoke(
        cli.app,
        [
            "assert-run",
            str(run_dir),
            "--require-episode-artifacts",
        ],
    )

    assert result.exit_code == 1
    assert "config.json task_ids missing episode task(s): refund_easy_001" in result.stdout


def test_assert_run_fails_for_run_config_agent_mismatch(tmp_path) -> None:
    run_dir = write_run(tmp_path)
    (run_dir / "config.json").write_text(
        json.dumps({"mode": "single", "agent_name": "oracle", "task_ids": ["refund_easy_001"]})
    )

    result = CliRunner().invoke(
        cli.app,
        [
            "assert-run",
            str(run_dir),
            "--require-agent",
            "react-browser",
            "--require-episode-artifacts",
        ],
    )

    assert result.exit_code == 1
    assert "config.json agent_name mismatch" in result.stdout


def test_assert_run_fails_for_missing_configured_task_episode(tmp_path) -> None:
    run_dir = write_run(tmp_path)
    (run_dir / "config.json").write_text(
        json.dumps(
            {
                "mode": "suite",
                "agent_name": "react-browser",
                "task_ids": ["refund_easy_001", "cancel_easy_002"],
            }
        )
    )

    result = CliRunner().invoke(
        cli.app,
        [
            "assert-run",
            str(run_dir),
            "--require-agent",
            "react-browser",
            "--require-episode-artifacts",
        ],
    )

    assert result.exit_code == 1
    assert "results.json missing configured task(s): cancel_easy_002" in result.stdout


def test_assert_run_fails_for_duplicate_episode_task_id(tmp_path) -> None:
    run_dir = write_run(tmp_path)
    results_path = run_dir / "results.json"
    results = json.loads(results_path.read_text())
    results["episodes"].append(dict(results["episodes"][0]))
    results_path.write_text(json.dumps(results))

    result = CliRunner().invoke(
        cli.app,
        [
            "assert-run",
            str(run_dir),
            "--require-agent",
            "react-browser",
            "--require-episode-artifacts",
        ],
    )

    assert result.exit_code == 1
    assert "results.json contains duplicate episode task_id: refund_easy_001" in result.stdout


def test_assert_run_fails_for_episode_artifact_verifier_mismatch(tmp_path) -> None:
    run_dir = write_run(tmp_path)
    verifier_path = run_dir / "episodes" / "refund_easy_001" / "verifier.json"
    verifier = json.loads(verifier_path.read_text())
    verifier["passed"] = False
    verifier_path.write_text(json.dumps(verifier))

    result = CliRunner().invoke(
        cli.app,
        [
            "assert-run",
            str(run_dir),
            "--require-agent",
            "react-browser",
            "--require-episode-artifacts",
        ],
    )

    assert result.exit_code == 1
    assert "verifier.json passed mismatch" in result.stdout


def test_assert_run_allows_process_gate_failure_with_passing_verifier(tmp_path) -> None:
    run_dir = write_run(tmp_path, passed=False)
    episode_dir = run_dir / "episodes" / "refund_easy_001"
    verifier_path = episode_dir / "verifier.json"
    verifier = json.loads(verifier_path.read_text())
    verifier["passed"] = True
    verifier["score"] = 1.0
    verifier["failure_tags"] = []
    verifier_path.write_text(json.dumps(verifier))

    metrics_path = episode_dir / "metrics.json"
    metrics = json.loads(metrics_path.read_text())
    metrics["score"] = 1.0
    metrics["failure_tags"] = ["process_violation"]
    metrics["required_apps_visited"] = False
    metrics["minimum_browser_actions_met"] = False
    metrics_path.write_text(json.dumps(metrics))
    (run_dir / "results.json").write_text(json.dumps({"episodes": [metrics], "pass_rate": 0.0}))
    generate_report(run_dir)

    result = CliRunner().invoke(
        cli.app,
        [
            "assert-run",
            str(run_dir),
            "--require-agent",
            "react-browser",
            "--require-episode-artifacts",
        ],
    )

    assert result.exit_code == 0
    assert "PASS run assertions" in result.stdout


def test_assert_run_fails_for_task_artifact_mismatch(tmp_path) -> None:
    run_dir = write_run(tmp_path)
    task_path = run_dir / "episodes" / "refund_easy_001" / "task.yaml"
    task_path.write_text(task_path.read_text().replace("task_id: refund_easy_001", "task_id: cancel_easy_002"))

    result = CliRunner().invoke(
        cli.app,
        [
            "assert-run",
            str(run_dir),
            "--require-agent",
            "react-browser",
            "--require-episode-artifacts",
        ],
    )

    assert result.exit_code == 1
    assert "task.yaml task_id mismatch" in result.stdout


def test_assert_run_fails_for_invalid_state_artifact_schema(tmp_path) -> None:
    run_dir = write_run(tmp_path)
    (run_dir / "episodes" / "refund_easy_001" / "initial_state.json").write_text('{"customers": "bad"}\n')

    result = CliRunner().invoke(
        cli.app,
        [
            "assert-run",
            str(run_dir),
            "--require-agent",
            "react-browser",
            "--require-episode-artifacts",
        ],
    )

    assert result.exit_code == 1
    assert "initial_state.json schema invalid" in result.stdout


def test_assert_run_fails_for_invalid_state_diff_artifact(tmp_path) -> None:
    run_dir = write_run(tmp_path)
    (run_dir / "episodes" / "refund_easy_001" / "state_diff.json").write_text("[]\n")

    result = CliRunner().invoke(
        cli.app,
        [
            "assert-run",
            str(run_dir),
            "--require-agent",
            "react-browser",
            "--require-episode-artifacts",
        ],
    )

    assert result.exit_code == 1
    assert "state_diff.json must be a JSON object" in result.stdout


def test_assert_run_fails_for_missing_trace_model_events(tmp_path) -> None:
    run_dir = write_run(tmp_path, model_calls=1)
    trace_path = run_dir / "episodes" / "refund_easy_001" / "trace.jsonl"
    trace_path.write_text(
        "\n".join(
            [
                json.dumps(trace_event("observation", {})),
                json.dumps(trace_event("browser_action", {})),
            ]
        )
        + "\n"
    )

    result = CliRunner().invoke(
        cli.app,
        [
            "assert-run",
            str(run_dir),
            "--require-agent",
            "react-browser",
            "--require-model-calls",
            "--require-browser-artifacts",
        ],
    )

    assert result.exit_code == 1
    assert "trace.jsonl missing event_type: model_call" in result.stdout
    assert "trace.jsonl missing event_type: model_response" in result.stdout


def test_assert_run_fails_for_unusable_required_trace_payloads(tmp_path) -> None:
    run_dir = write_run(tmp_path)
    trace_path = run_dir / "episodes" / "refund_easy_001" / "trace.jsonl"
    trace_path.write_text(
        "\n".join(
            [
                json.dumps(trace_event("observation", {})),
                json.dumps(trace_event("browser_action", {})),
                json.dumps(trace_event("model_call", {})),
                json.dumps(trace_event("model_response", {})),
            ]
        )
        + "\n"
    )

    result = CliRunner().invoke(
        cli.app,
        [
            "assert-run",
            str(run_dir),
            "--require-agent",
            "react-browser",
            "--require-model-calls",
            "--require-browser-artifacts",
        ],
    )

    assert result.exit_code == 1
    assert "trace.jsonl missing usable observation payload" in result.stdout
    assert "trace.jsonl missing usable browser_action payload" in result.stdout
    assert "trace.jsonl missing usable model_call payload" in result.stdout
    assert "trace.jsonl missing usable model_response payload" in result.stdout


def test_assert_run_fails_for_invalid_trace_json(tmp_path) -> None:
    run_dir = write_run(tmp_path)
    trace_path = run_dir / "episodes" / "refund_easy_001" / "trace.jsonl"
    trace_path.write_text("{not-json}\n")

    result = CliRunner().invoke(
        cli.app,
        [
            "assert-run",
            str(run_dir),
            "--require-agent",
            "react-browser",
            "--require-model-calls",
            "--require-browser-artifacts",
        ],
    )

    assert result.exit_code == 1
    assert "trace.jsonl contains invalid JSON on line 1" in result.stdout


def test_assert_run_fails_for_trace_schema_error(tmp_path) -> None:
    run_dir = write_run(tmp_path)
    trace_path = run_dir / "episodes" / "refund_easy_001" / "trace.jsonl"
    trace_path.write_text(json.dumps({"step": 1, "event_type": "observation", "payload": {}}) + "\n")

    result = CliRunner().invoke(
        cli.app,
        [
            "assert-run",
            str(run_dir),
            "--require-agent",
            "react-browser",
            "--require-browser-artifacts",
        ],
    )

    assert result.exit_code == 1
    assert "trace.jsonl line 1 schema invalid: episode_id: Field" in result.stdout
    assert "required" in result.stdout


def test_assert_run_fails_for_empty_browser_artifacts(tmp_path) -> None:
    run_dir = write_run(tmp_path)
    write_empty_browser_artifacts(run_dir)
    result = CliRunner().invoke(
        cli.app,
        [
            "assert-run",
            str(run_dir),
            "--require-agent",
            "react-browser",
            "--require-model-calls",
            "--require-browser-artifacts",
        ],
    )
    assert result.exit_code == 1
    assert "trace.jsonl is empty" in result.stdout
    assert "browser_trace.zip is empty" in result.stdout
    assert "browser_video.webm is empty" in result.stdout
    assert "screenshots are empty" in result.stdout


def test_assert_run_fails_for_invalid_browser_binary_artifacts(tmp_path) -> None:
    run_dir = write_run(tmp_path)
    episode_dir = run_dir / "episodes" / "refund_easy_001"
    (episode_dir / "browser_trace.zip").write_bytes(b"not-a-zip")
    (episode_dir / "browser_video.webm").write_bytes(b"not-webm")
    (episode_dir / "screenshots" / "step_001.png").write_bytes(b"not-png")

    result = CliRunner().invoke(
        cli.app,
        [
            "assert-run",
            str(run_dir),
            "--require-agent",
            "react-browser",
            "--require-model-calls",
            "--require-browser-artifacts",
        ],
    )

    assert result.exit_code == 1
    assert "browser_trace.zip is not a valid zip file" in result.stdout
    assert "browser_video.webm is not a valid WebM file" in result.stdout
    assert "screenshot file(s) are not valid PNG: step_001.png" in result.stdout


def test_assert_run_fails_for_missing_episode_artifacts(tmp_path) -> None:
    run_dir = write_run(tmp_path)
    (run_dir / "episodes" / "refund_easy_001" / "verifier.json").unlink()

    result = CliRunner().invoke(
        cli.app,
        [
            "assert-run",
            str(run_dir),
            "--require-agent",
            "react-browser",
            "--require-episode-artifacts",
        ],
    )

    assert result.exit_code == 1
    assert "missing verifier.json" in result.stdout
