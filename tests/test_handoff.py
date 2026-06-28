from pathlib import Path
import os

from supportops.cli import build_acceptance_status


ROOT = Path(__file__).resolve().parents[1]


def test_handoff_lists_cli_return_commands() -> None:
    handoff = (ROOT / "docs" / "handoff.md").read_text()
    readme = (ROOT / "README.md").read_text()
    status = build_acceptance_status(include_docker=True)
    for command in status["return_commands"]:
        assert command in handoff or command in readme


def test_cli_return_command_scripts_are_executable() -> None:
    status = build_acceptance_status(include_docker=True)
    for command in status["return_commands"]:
        script = ROOT / command.split()[0]
        assert script.exists()
        assert os.access(script, os.X_OK)


def test_justfile_exposes_return_path_recipes() -> None:
    justfile = (ROOT / "justfile").read_text()
    for recipe in (
        "check:",
        "status:",
        "env-check:",
        "keyed-check:",
        "browser-smoke",
        "browser-suite",
        "acceptance ",
        "acceptance-docker",
        "docker-smoke:",
        "demo ",
    ):
        assert recipe in justfile
    for command in (
        "scripts/check.sh",
        "uv run supportops acceptance-status --include-docker",
        "uv run supportops acceptance-status --strict-env",
        "scripts/keyed_check.sh",
        "scripts/final_acceptance.sh smoke",
        "scripts/final_acceptance.sh suite",
        "scripts/final_acceptance.sh all",
        "SUPPORTOPS_REQUIRE_DOCKER=1 scripts/final_acceptance.sh all",
        "scripts/run_docker_smoke.sh",
        "scripts/prepare_demo.sh",
    ):
        assert command in justfile


def test_precommit_covers_shell_script_syntax() -> None:
    precommit = (ROOT / ".pre-commit-config.yaml").read_text()
    assert "shell-script-syntax" in precommit
    assert "bash -n" in precommit
    assert "find scripts" in precommit


def test_ci_installs_playwright_linux_dependencies_before_full_gate() -> None:
    ci = (ROOT / ".github" / "workflows" / "ci.yaml").read_text()
    assert "astral-sh/setup-uv" in ci
    assert "pnpm/action-setup" in ci
    assert "uv run playwright install --with-deps chromium" in ci
    assert "scripts/check.sh" in ci
    assert ci.index("uv run playwright install --with-deps chromium") < ci.index("scripts/check.sh")


def test_handoff_documents_env_keys_from_example() -> None:
    handoff = (ROOT / "docs" / "handoff.md").read_text()
    readme = (ROOT / "README.md").read_text()
    env_example = (ROOT / ".env.example").read_text()
    keys = [
        line.split("=", 1)[0]
        for line in env_example.splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    ]
    for key in keys:
        assert f"{key}=" in env_example
        assert key in readme
        assert key in handoff


def test_handoff_documents_keyed_readiness_check() -> None:
    handoff = (ROOT / "docs" / "handoff.md").read_text()
    readme = (ROOT / "README.md").read_text()
    script = (ROOT / "scripts" / "keyed_check.sh").read_text()
    for document in (handoff, readme):
        assert "just keyed-check" in document
        assert "scripts/keyed_check.sh" in document
    assert "uv run supportops acceptance-status --include-docker --strict-keyed" in script


def test_bootstrap_creates_env_from_example_when_missing() -> None:
    bootstrap = (ROOT / "scripts" / "bootstrap.sh").read_text()
    assert "[[ ! -f .env && -f .env.example ]]" in bootstrap
    assert "cp .env.example .env" in bootstrap
    assert "Created .env from .env.example" in bootstrap
    assert bootstrap.index("cp .env.example .env") < bootstrap.index("uv run supportops doctor")


def test_final_acceptance_runs_full_local_gate_and_keyed_paths() -> None:
    script = (ROOT / "scripts" / "final_acceptance.sh").read_text()
    assert "uv run supportops doctor --strict" in script
    assert "scripts/check.sh" in script
    assert "has_openai_api_key" in script
    assert "scripts/run_browser_eval.sh" in script
    assert "scripts/run_browser_suite.sh" in script
    assert "all)" in script
    assert "scripts/run_docker_smoke.sh" in script
    assert "SUPPORTOPS_ACCEPTANCE_TASK" in script
    assert "SUPPORTOPS_ACCEPTANCE_SUITE" in script
    assert "build_env_file_status" in script
    assert ".env is missing expected key(s)" in script
    assert "get_task(task_id)" in script
    assert "validate_suite(suite)" in script
    assert script.index("get_task(task_id)") < script.index("uv run supportops doctor --strict")
    assert script.index("validate_suite(suite)") < script.index("uv run supportops doctor --strict")
    assert script.index("build_env_file_status") < script.index("uv run supportops doctor --strict")
    assert "SUPPORTOPS_REQUIRE_DOCKER" in script
    assert script.index("SUPPORTOPS_REQUIRE_DOCKER") < script.index("scripts/check.sh")
    assert script.index("SUPPORTOPS_REQUIRE_DOCKER") < script.index('scripts/run_browser_eval.sh "$SMOKE_TASK"')
    assert "Docker daemon not ready; skipped Docker smoke." in script
    assert script.index("Usage: scripts/final_acceptance.sh") < script.index("uv run supportops doctor --strict")


def test_final_acceptance_rejects_unknown_targets_before_expensive_gates() -> None:
    script = (ROOT / "scripts" / "final_acceptance.sh").read_text()
    assert script.index("SUPPORTOPS_ACCEPTANCE_TASK") < script.index("SUPPORTOPS_REQUIRE_DOCKER")
    assert script.index("SUPPORTOPS_ACCEPTANCE_TASK") < script.index("scripts/check.sh")
    assert script.index("SUPPORTOPS_ACCEPTANCE_SUITE") < script.index("scripts/check.sh")


def test_keyed_browser_scripts_assert_model_and_browser_artifacts() -> None:
    smoke = (ROOT / "scripts" / "run_browser_eval.sh").read_text()
    suite = (ROOT / "scripts" / "run_browser_suite.sh").read_text()
    for script in (smoke, suite):
        assert "scripts/lib/urls.sh" in script
        assert "load_supportops_urls" in script
        assert "$SUPPORTOPS_SCRIPT_API_BASE/api/health" in script
        assert "$SUPPORTOPS_SCRIPT_WEB_BASE" in script
        assert "$SUPPORTOPS_SCRIPT_API_PORT" in script
        assert "$SUPPORTOPS_SCRIPT_WEB_PORT" in script
        assert "uv run supportops acceptance-status --strict-env" in script
        assert "uv run supportops doctor --strict" in script
        assert script.index("uv run supportops acceptance-status --strict-env") < script.index("uv run supportops doctor --strict")
        assert "run-one --task" in script or "run-suite --suite" in script
        assert "--agent react-browser" in script
        assert "supportops assert-run runs/latest" in script
        assert "--require-agent react-browser" in script
        assert "--require-model-calls" in script
        assert "--require-episode-artifacts" in script
        assert "--require-browser-artifacts" in script
        assert "supportops report runs/latest" in script


def test_doctor_strict_covers_settings_urls_for_browser_scripts() -> None:
    cli_source = (ROOT / "supportops" / "cli.py").read_text()
    assert '"api_base_url": is_valid_http_base_url(settings.api_base)' in cli_source
    assert '"web_base_url": is_valid_http_base_url(settings.web_base)' in cli_source
    assert "SUPPORTOPS_API_BASE must be an absolute http(s) URL" in cli_source
    assert "SUPPORTOPS_WEB_BASE must be an absolute http(s) URL" in cli_source


def test_direct_browser_scripts_validate_targets_before_starting_servers() -> None:
    keyed_smoke = (ROOT / "scripts" / "run_browser_eval.sh").read_text()
    keyed_suite = (ROOT / "scripts" / "run_browser_suite.sh").read_text()
    scripted_smoke = (ROOT / "scripts" / "run_browser_smoke.sh").read_text()

    for script in (keyed_smoke, scripted_smoke):
        assert "SUPPORTOPS_BROWSER_TASK" in script
        assert "get_task(task_id)" in script
        assert script.index("get_task(task_id)") < script.index("mkdir -p .devlogs")
        assert script.index("get_task(task_id)") < script.index("uv run supportops doctor")
        assert script.index("get_task(task_id)") < script.index("uv run uvicorn")

    assert keyed_smoke.index("get_task(task_id)") < keyed_smoke.index("uv run supportops acceptance-status --strict-env")

    assert "SUPPORTOPS_BROWSER_SUITE" in keyed_suite
    assert "validate_suite(suite)" in keyed_suite
    assert keyed_suite.index("validate_suite(suite)") < keyed_suite.index("mkdir -p .devlogs")
    assert keyed_suite.index("validate_suite(suite)") < keyed_suite.index("uv run supportops acceptance-status --strict-env")
    assert keyed_suite.index("validate_suite(suite)") < keyed_suite.index("uv run supportops doctor --strict")
    assert keyed_suite.index("validate_suite(suite)") < keyed_suite.index("uv run uvicorn")


def test_local_dev_and_browser_smoke_scripts_use_settings_urls() -> None:
    url_helper = (ROOT / "scripts" / "lib" / "urls.sh").read_text()
    assert "supportops.config import settings" in url_helper
    assert "SUPPORTOPS_SCRIPT_API_BASE" in url_helper
    assert "SUPPORTOPS_SCRIPT_WEB_BASE" in url_helper
    assert "VITE_PROXY_API_TARGET" in url_helper

    for relative_path in ("scripts/dev.sh", "scripts/run_browser_smoke.sh"):
        script = (ROOT / relative_path).read_text()
        assert "scripts/lib/urls.sh" in script
        assert "load_supportops_urls" in script
        assert "$SUPPORTOPS_SCRIPT_API_PORT" in script
        assert "$SUPPORTOPS_SCRIPT_WEB_PORT" in script
        assert "127.0.0.1 --port 8000" not in script
        assert "127.0.0.1 > .devlogs" not in script


def test_docker_smoke_script_checks_compose_runtime_contract() -> None:
    script = (ROOT / "scripts" / "run_docker_smoke.sh").read_text()
    for expected in (
        "uv run supportops acceptance-status --strict-docker",
        "docker compose config",
        "assert_host_ports_available",
        "Host port(s) already in use",
        "Stop local API/web dev servers",
        "docker compose up -d",
        "http://127.0.0.1:8000/api/health",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:8000/api/customers",
        "Expected at least 20 seeded customers",
        "http://127.0.0.1:5173/customers",
        '<div id="root">',
        "docker compose ps",
        "docker compose down",
        "KEEP_DOCKER_STACK",
    ):
        assert expected in script


def test_docker_compose_defines_api_web_health_and_isolated_volumes() -> None:
    compose = (ROOT / "docker-compose.yaml").read_text()
    for expected in (
        "api:",
        "web:",
        "uv run supportops seed --seed 42",
        "uv run supportops dev --host 0.0.0.0",
        "pnpm --filter @supportops/web dev --host 0.0.0.0",
        "condition: service_healthy",
        "api-venv:/app/.venv",
        "web-node-modules:/app/node_modules",
        "web-app-node-modules:/app/apps/web/node_modules",
        "healthcheck:",
        "8000:8000",
        "5173:5173",
    ):
        assert expected in compose


def test_dockerignore_excludes_local_runtime_artifacts() -> None:
    dockerignore = (ROOT / ".dockerignore").read_text()
    for expected in (
        ".env",
        ".venv",
        "node_modules",
        ".pnpm-store",
        "apps/web/node_modules",
        "apps/web/dist",
        "dist",
        "runs",
        "supportops.db",
        ".devlogs",
    ):
        assert expected in dockerignore


def test_prepare_demo_script_checks_review_artifacts() -> None:
    script = (ROOT / "scripts" / "prepare_demo.sh").read_text()
    for expected in (
        "scripts/run_browser_task.sh",
        "uv run supportops report runs/latest",
        "trace.jsonl",
        "verifier.json",
        "metrics.json",
        "state_diff.json",
        "browser_trace.zip",
        "browser_video.webm",
        "screenshots",
        "demo_manifest.md",
        "uv run supportops replay",
        "uv run playwright show-trace",
    ):
        assert expected in script


def test_public_release_docs_cover_story_assets() -> None:
    architecture = (ROOT / "docs" / "architecture.md").read_text()
    design = (ROOT / "docs" / "design.md").read_text()
    release = (ROOT / "docs" / "release_checklist.md").read_text()
    launch = (ROOT / "docs" / "launch_thread.md").read_text()

    for expected in ("flowchart LR", "Task YAML", "FastAPI API", "Playwright browser agent", "Hidden state verifier"):
        assert expected in architecture
    for expected in ("durable state transitions", "Browser mode", "Tool mode", "Step-based interruptions"):
        assert expected in design
    for expected in (
        "scripts/check.sh",
        "smoke_5",
        "scripts/prepare_demo.sh refund_easy_001",
        "scripts/final_acceptance.sh smoke refund_easy_001",
        "scripts/final_acceptance.sh all support_v0",
        "SUPPORTOPS_REQUIRE_DOCKER=1 scripts/final_acceptance.sh all support_v0",
        "scripts/run_docker_smoke.sh",
        "docs/architecture.md",
        "docs/design.md",
    ):
        assert expected in release
    assert "fail before the full local gate and long keyed browser runs" in release
    for expected in ("20-second browser clip", "Architecture diagram", "Failure taxonomy", "Pass-rate table"):
        assert expected in launch
