# Handoff

The current recorded evidence includes a complete keyed browser acceptance path with OpenRouter and Docker.

For a requirement-by-requirement status map, see `docs/completion_audit.md`.

## Return Steps

On a fresh checkout, `scripts/bootstrap.sh` creates an ignored local `.env` from `.env.example` if it is missing.
Keep `.env` uncommitted and fill one model-provider key only when you want keyed browser runs.
You can verify the file shape without starting long checks:

```bash
just env-check
# or, without just:
uv run supportops acceptance-status --strict-env
```

Set one of:

```bash
OPENAI_API_KEY=...
SUPPORTOPS_OPENAI_API_KEY=...
OPENROUTER_API_KEY=...
```

The default model is `SUPPORTOPS_MODEL=gpt-5-mini`. The bundled cost defaults are for that model; update `SUPPORTOPS_INPUT_COST_PER_MILLION_TOKENS` and `SUPPORTOPS_OUTPUT_COST_PER_MILLION_TOKENS` if you change models.
The default database is `SUPPORTOPS_DATABASE_URL=sqlite:///supportops.db`; leave it as-is for the normal local return path.

Leave `VITE_API_BASE` blank for the normal local/dev-server path. The frontend will call relative `/api` routes through Vite's proxy. Vite reads `VITE_*` values from the repo-root `.env`. Local dev and browser scripts start uvicorn/Vite from `SUPPORTOPS_API_BASE` and `SUPPORTOPS_WEB_BASE`; they export `VITE_PROXY_API_TARGET` from `SUPPORTOPS_API_BASE` when it is not already set. Docker Compose overrides it to `http://api:8000`.

Then run:

```bash
scripts/check.sh
```

After filling one model key, verify keyed browser readiness without starting a run:

```bash
just keyed-check
# or, without just:
scripts/keyed_check.sh
```

For the shortest inspectable benchmark run:

```bash
uv run supportops run-suite --suite smoke_5 --agent oracle-tool
uv run supportops report runs/latest
uv run supportops replay runs/latest/episodes/refund_easy_001
```

Then run the keyed smoke acceptance:

```bash
scripts/final_acceptance.sh smoke refund_easy_001
```

For a quick readiness summary before running the long acceptance path:

```bash
uv run supportops acceptance-status --include-docker
uv run supportops acceptance-status --json
```

The acceptance-status command reports dependency, suite, key, optional Docker readiness, and `missing_preconditions` without starting the long browser run.
Docker readiness checks Docker CLI/daemon plus the `support_v0` task contract; it does not require host Playwright browser readiness because Compose supplies the app runtime.

The final acceptance script performs:

- early task/suite validation
- strict dependency and key preflight
- full local static/test/build/baseline gate
- API and Vite startup when needed
- keyed `react-browser` smoke run
- run assertions for pass rate, model calls, screenshots, traces, Playwright trace, and browser video

The direct keyed scripts also run strict `.env`, dependency, key, and browser-tooling preflight:

```bash
scripts/run_browser_eval.sh refund_easy_001
scripts/run_browser_suite.sh support_v0
```

For the full keyed benchmark:

```bash
scripts/final_acceptance.sh suite support_v0
```

The suite path asserts episode count, `react-browser`, model calls, screenshots, traces, Playwright traces, and videos for every task. It does not require all tasks to pass, because model failures are expected benchmark output.

Latest live keyed evidence in this workspace:

- `scripts/final_acceptance.sh all support_v0` passed on 2026-05-29. It ran strict preflight, `scripts/check.sh`, keyed smoke, full keyed `support_v0`, run assertions, and Docker smoke.
- `scripts/final_acceptance.sh smoke refund_easy_001` passed with OpenRouter, `react-browser`, model/tool calls, screenshots, Playwright trace, browser video, and verifier score 1.0.
- `scripts/run_browser_suite.sh smoke_5` passed 5/5 with OpenRouter across refund, cancellation, replacement, VIP credit, and fraud-escalation scenarios.
- `scripts/run_browser_suite.sh support_v0` completed all 50 tasks with OpenRouter in `runs/2026-05-29_18-09-39-346573` during final acceptance; run assertions passed for model calls, task/state/verifier/metrics artifacts, trace events, screenshots, Playwright traces, and browser videos. The benchmark pass rate was 80%, with remaining failures reported mostly as semantic `missed_interruption` cases.
- `scripts/check.sh` passed after the keyed-agent changes with 219 pytest tests, mypy, ruff, wheel install, frontend build, suite validation, oracle baselines, and scripted browser smoke.
- `scripts/run_docker_smoke.sh` passed after the keyed-agent changes with API/web health, seeded customer check, Vite shell check, and teardown.

For the complete return pass in one command:

```bash
just acceptance
# or, without just:
scripts/final_acceptance.sh all support_v0
```

The `all` mode runs the keyed smoke, full keyed suite, and Docker smoke when Docker Desktop or OrbStack is running. If Docker is not running, it prints the Docker follow-up command instead of hiding the skipped runtime check.
To make Docker mandatory in the same return command, run:

```bash
just acceptance-docker
# or, without just:
SUPPORTOPS_REQUIRE_DOCKER=1 scripts/final_acceptance.sh all support_v0
```

With `SUPPORTOPS_REQUIRE_DOCKER=1`, Docker readiness is checked before the full local gate and long keyed browser runs.

## Useful Outputs

- Latest run summary: `runs/latest/results.json`
- Run configuration: `runs/latest/config.json`
- Markdown report: `runs/latest/report.md`
- Episode trace: `runs/latest/episodes/<task_id>/trace.jsonl`
- Browser trace: `runs/latest/episodes/<task_id>/browser_trace.zip`
- Browser video: `runs/latest/episodes/<task_id>/browser_video.webm`

Inspect a trace with:

```bash
uv run supportops replay runs/latest/episodes/refund_easy_001
```

Prepare the short demo/review package with:

```bash
scripts/prepare_demo.sh refund_easy_001
```

That command runs the scripted browser smoke if the latest run does not already contain browser artifacts, regenerates the report, checks trace/video/screenshot artifacts, and writes `runs/latest/episodes/refund_easy_001/demo_manifest.md`.

## Docker Path

`docker compose config` validates in this workspace. To run the containerized stack, Docker Desktop or OrbStack must be running:

```bash
uv run supportops doctor --include-docker
scripts/run_docker_smoke.sh
```

The API should be available at `http://127.0.0.1:8000/api/health` and the web UI at `http://127.0.0.1:5173/customers`.

The compose file masks host `.venv` and `node_modules` with Docker volumes so Linux containers do not reuse macOS-generated dependencies.
It also defines API and web health checks, so `docker compose ps` should show healthy services after startup.
By default, `scripts/run_docker_smoke.sh` tears the stack down after checks pass. Set `KEEP_DOCKER_STACK=1` to leave containers running for manual inspection.
