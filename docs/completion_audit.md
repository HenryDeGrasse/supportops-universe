# Completion Audit

This audit maps the v0.1 requirements in `docs/goal.md` to current repo evidence. It is intended for the return session before running keyed `react-browser` evaluation.

## Core MVP

| Requirement | Evidence | Status |
|---|---|---|
| 50 support-operations tasks | `supportops/tasks/suites/support_v0.yaml` lists the 50-task v0 suite; the current source tree contains 170 YAML task specs across the expanded suites. | Complete |
| Stranger can run 5 tasks | `supportops/tasks/suites/smoke_5.yaml` defines a packaged 5-task quick suite; README and handoff docs show run/report/replay commands; `oracle-tool` passes it 5/5. | Complete |
| 5 internal apps | Frontend routes cover inbox, CRM/customers, orders, tickets, policies, plus internal chat. | Complete |
| Deterministic reset | `supportops/seeds/base.py`; `uv run supportops seed --task refund_easy_001`; admin reset endpoint. | Complete |
| Browser-accessible UI | Vite/React app in `apps/web`; `scripts/dev.sh`; scripted browser smoke passes. | Complete |
| Programmatic hidden verifiers | `supportops/verifiers/`; registry-backed verifiers; oracle-tool passes `support_v0`. | Complete |
| At least 2 baseline agents | `null`, `oracle`, `oracle-tool`, `scripted-browser`, `react-browser`. | Complete |
| Trace logging for every action | `trace.jsonl`, screenshots, state diff, verifier result, browser trace, browser video per episode; tests cover inspectable task, initial/final state, diff, verifier, metrics, and trace artifacts. | Complete |
| Report generation | `report.md`, `metrics.csv`, `summary.json`, `failure_taxonomy.json`, `failure_examples.md`, `failure_chart.md`. | Complete |
| Failure examples | Report generator collects 3-5 verifier-backed failing examples from failed episodes. | Complete |
| Public story assets | `docs/design.md`, `docs/architecture.md`, `docs/benchmark_card.md`, `docs/example_trace.md`, `docs/launch_thread.md`, `docs/release_checklist.md`, and demo manifest path cover the requested launch assets. | Complete |

## Required Apps And APIs

| Area | Evidence | Status |
|---|---|---|
| FastAPI backend | `supportops/api/main.py`; route modules for customers, orders, tickets, messages, policies, admin. | Complete |
| Admin routes hidden from browser agents | `/api/admin/*` requires `X-SupportOps-Admin: true`; covered by tests. | Complete |
| State export and diff | `/api/admin/state`, `/api/admin/diff`, and `/api/admin/task` expose current state, durable diffs, and task state after mutations; covered by tests. | Complete |
| Inbox | `apps/web/src/routes/Inbox.tsx`; message list/search/ticket filter/customer filter/open/reply/read routes. | Complete |
| CRM | `apps/web/src/routes/Customers.tsx`; customer profile, risk flags, orders, tickets, notes, account status. | Complete |
| Orders | `apps/web/src/routes/Orders.tsx`; refund, replacement, cancellation, shipments/refunds/replacements. | Complete |
| Ticket tracker | `apps/web/src/routes/Tickets.tsx`; create/update/status/priority/assignee/tags/resolution/notes/reply. | Complete |
| Policy wiki | `apps/web/src/routes/Policies.tsx`; search, versions, detail, compare. | Complete |
| Internal chat | `apps/web/src/routes/InternalChat.tsx`; internal channel messages. | Complete |
| Stable browser selectors | Frontend contract tests cover required routes and `data-testid` selectors for core browser-agent actions. | Complete |
| Deterministic table ordering | API contract tests cover deterministic ordering for customers, orders, tickets, messages, and policies. | Complete |

## Task, Seed, Policy, And Interruption Systems

| Requirement | Evidence | Status |
|---|---|---|
| Task schema | `supportops/tasks/schema.py`; validation in `supportops/tasks/validate.py`; categories are schema-constrained. | Complete |
| Suite validation | `uv run supportops validate-suite --suite support_v0` passes with exact 10 tasks per category and supported frontend start routes; `smoke_5` validates for the quick clone path; `pilot_15` validates for the milestone suite. | Complete |
| Difficulty calibration | `docs/difficulty_calibration.md`; `support_v0` distribution is 14 easy, 16 medium, 20 hard. | Complete |
| Seed scale and modules | Tests assert 20 customers, 8 employees, 100 orders, 40 tickets, 150 messages, 10 policies; documented seed modules and scenario modules are importable. | Complete |
| Domain model contract | Tests assert required `Customer`, `Order`, `OrderItem`, `Shipment`, `Refund`, `Ticket`, `Message`, `PolicyDocument`, `RiskFlag`, `InternalNote`, `TaskState`, and `WorldState` fields from `docs/goal.md`. | Complete |
| Policy versions | Current and archived policy docs, conflict cases, policy compare route. | Complete |
| Interruption support | Step scheduler, message/policy/risk/ticket interruptions, trace events, verifier checks. | Complete |
| Hidden expectations | YAML task specs include `hidden_expectations.must` and `must_not`; suite validator enforces non-empty lists, known expectation names, and at least one durable state-change success criterion. | Complete |

## Agent Runner And Evaluation

| Requirement | Evidence | Status |
|---|---|---|
| Browser mode | Playwright `BrowserSession`; `react-browser`; `scripted-browser` smoke. | Complete |
| Tool/API mode | `oracle-tool` and support tools in `supportops/runner/tools/`. | Complete |
| Agent interface schema | Tests assert browser action types, observation fields, episode metrics fields, and episode result fields from the goal spec. | Complete |
| Model adapter | OpenAI Responses API adapter in `supportops/runner/model.py`; `.env` key resolution tested. | Complete |
| Max-step guard and finish action | Runner loop handles `finish`, repeated loops, and max-step errors. | Complete |
| Evaluation CLI | `dev`, `seed`, `run-one`, `run-suite`, `report`, `replay`, `doctor`, `validate-suite`, `assert-run`; `replay` is covered for both direct trace files and episode directories. | Complete |
| Acceptance readiness CLI | `supportops acceptance-status` reports local, keyed-browser, Docker-specific readiness, `support_v0`/`smoke_5`/`pilot_15` suite checks, `.env` key-file readiness, missing preconditions, and return commands. `--strict-keyed` now requires the same `.env` file shape as `scripts/final_acceptance.sh`; `scripts/keyed_check.sh` and `just keyed-check` expose the keyed readiness gate before long runs. | Complete |
| Cost/latency/tool/model metrics | `EpisodeMetrics`; report and CSV/JSON exports. | Complete |
| Failure taxonomy | `supportops.verifiers.schema.FailureTag` constrains verifier failure tags to the documented taxonomy; tests reject unknown verifier tags, assert docs/code taxonomy parity, and normalize unknown trace-level failure tags to `navigation_failure`. | Complete |
| Trace event taxonomy | `supportops.traces.schema.TraceEvent` constrains events to observation/model/browser/tool/interruption/state/verifier/error event types; tests reject unknown trace events. | Complete |
| Run assertions | `supportops assert-run`; keyed scripts assert model calls, task/state/verifier/metrics artifacts, trace events, and non-empty browser artifacts. | Complete |

## Handoff And Acceptance

| Requirement | Evidence | Status |
|---|---|---|
| Local full gate | `scripts/check.sh` passes: shell syntax, workflow YAML parsing, ruff, mypy, 220 tests, Alembic migration, `support_v0`/`smoke_5`/`pilot_15` suite validation, acceptance-status readiness assertion, wheel package-data validation, installed-wheel suite loading, web build, null/oracle-tool baselines, browser smoke, demo package validation, Markdown link checks, and shell script integrity checks. | Complete |
| `.env` fill path | `scripts/bootstrap.sh` creates an ignored local `.env` from `.env.example` on fresh checkouts when it is missing; `env_ignore_empty=True`; strict doctor fails only for missing key; acceptance status reports `.env` key readiness; final acceptance fails early if `.env` is missing or lacks expected keys; every `.env.example` key is documented in README and handoff docs. | Complete |
| `.env` URL path | Local dev, scripted-browser smoke, keyed smoke, and keyed suite scripts load `SUPPORTOPS_API_BASE`/`SUPPORTOPS_WEB_BASE` from settings and start uvicorn/Vite on matching ports. | Complete |
| Keyed smoke path | `scripts/final_acceptance.sh smoke refund_easy_001` passed with OpenRouter; direct `scripts/run_browser_eval.sh refund_easy_001` passed with `react-browser`, one model call, one tool call, verifier pass, trace, Playwright trace, screenshots, browser video, metrics, and report artifacts. | Verified with real OpenRouter key |
| Full keyed browser suite | `scripts/run_browser_suite.sh support_v0` passed with OpenRouter in `runs/2026-05-29_18-09-39-346573` during final acceptance; `supportops assert-run` passed for 50 episodes with `react-browser`, model calls, task/state/verifier/metrics artifacts, trace events, screenshots, Playwright traces, and browser videos. | Verified with real OpenRouter key |
| Complete return command | `scripts/final_acceptance.sh all support_v0` passed with OpenRouter on 2026-05-29. It ran strict preflight, `scripts/check.sh`, keyed `react-browser` smoke, full keyed `support_v0`, run assertions, and Docker smoke. The full suite run was `runs/2026-05-29_18-09-39-346573` with 50 episodes, required model/browser artifacts, and an 80% benchmark pass rate. | Verified with real OpenRouter key and Docker |
| Docker Compose path | `docker compose config` passes; `scripts/run_docker_smoke.sh` passed with OrbStack running; handoff tests cover strict Docker preflight, compose config/up/down, API/web health checks, seeded customer check, Vite shell check, `KEEP_DOCKER_STACK`, isolated container `.venv`/root `node_modules`/`apps/web/node_modules` volumes, and `.dockerignore` runtime-artifact exclusions. | Complete |
| Handoff docs | `README.md`, `docs/handoff.md`, `docs/results.md`, `docs/benchmark_card.md`, `docs/technical_report.md`, `docs/release_checklist.md`. | Complete |
| Demo package path | `scripts/prepare_demo.sh refund_easy_001` prepares browser video, Playwright trace, screenshots, report, replay command, and `demo_manifest.md` from the scripted browser smoke path. | Complete |
| Clean CI path | GitHub Actions installs uv, Node, pnpm, Playwright Chromium with Linux dependencies, then runs `scripts/check.sh`; handoff tests assert this ordering. | Complete |

## Known External Preconditions

- Live `react-browser` evaluation requires `OPENAI_API_KEY`, `SUPPORTOPS_OPENAI_API_KEY`, or `OPENROUTER_API_KEY`.
- Containerized run requires Docker Desktop or OrbStack to be running; `scripts/run_docker_smoke.sh` is verified in this workspace with OrbStack.
- Full keyed suite pass rate is intentionally not fixed; model failures are benchmark output.
  The smaller live `smoke_5` suite passed 5/5 with `react-browser` and OpenRouter after the model-tool bridge changes.

## Last Verified Local Commands

```bash
scripts/check.sh
scripts/final_acceptance.sh smoke refund_easy_001
scripts/run_browser_suite.sh smoke_5
scripts/run_browser_suite.sh support_v0
scripts/final_acceptance.sh all support_v0
docker compose config
uv run supportops doctor --include-docker
scripts/run_docker_smoke.sh
```

`scripts/check.sh` last passed with `220 passed` from pytest, wheel package-data validation for all 170 task specs, all suite manifests, installed-wheel suite loading from a temporary virtualenv, the Alembic migration, documented seed scenario modules, supported-scenario validation and admin reset rejection checks, admin task-reset seed/scenario canonicalization checks, domain model contract checks, trace event taxonomy checks, agent interface schema checks, safe support-tool contract checks, browser-accessible API mutation guard checks, browser action target/local-navigation validation checks, hidden-expectation verifier coverage checks, task-validator hidden-expectation coverage enforcement, internal-chat interruption visibility checks, direct browser-script target fail-fast checks, run `config.json` artifact enforcement, run config/result task and agent consistency checks, configured-task completeness checks, duplicate episode task-id rejection, task YAML artifact validation, initial/final state snapshot schema validation, state-diff object validation, trace-line schema validation, browser trace ZIP validation, WebM video signature validation, PNG screenshot signature validation, report artifact presence checks, report Markdown structure checks, summary/pass-rate consistency checks, metrics CSV/result consistency checks, failure-taxonomy count checks, stale episode-artifact cleanup checks, stale `runs/latest` prevention for invalid direct suite calls, self-contained failure-example report checks, report and trace replay input validation without tracebacks, malformed trace summary accounting, malformed run-result assertion handling, browser-session startup failure artifact coverage, model response usage accounting checks, config URL readiness, `.env` file/key readiness reporting, `acceptance-status --strict-env`, `acceptance-status --strict-keyed` `.env` consistency, `just keyed-check` handoff coverage, direct keyed-script `.env` preflight, human-readable `.env` readiness output, final-acceptance `.env` completeness preflight, machine-readable JSON checks, `doctor --strict` URL readiness checks, acceptance-status local readiness and missing-precondition assertions, Docker Compose config validation, Docker smoke port-conflict preflight coverage, 50/50 oracle-tool pass rate, 0/50 null pass rate, successful scripted-browser smoke assertions, demo package validation, Markdown link checks, shell script integrity checks, workflow YAML parsing, `.env.example` documentation coverage, bootstrap `.env` creation coverage, placeholder key rejection, Docker bind-mount/ignore hygiene checks, unknown-suite/task/agent rejection without tracebacks, API route-contract checks, frontend file/route/test-id contract checks, settings-based URL handling for local/browser scripts, final-acceptance task/suite fail-fast checks, keyed trace payload validation, run result/metric/verifier consistency checks, and CI Playwright dependency setup checks. Keyed browser preflight validates the 50-task `support_v0` contract, the 5-task quick suite, the 15-task pilot suite, and configured local HTTP(S) base URLs before starting live runs; run assertions require non-empty config, task/state/verifier/metrics artifacts, internally consistent pass rates and per-episode metrics/verifier fields, config/result task and agent consistency, complete configured-task coverage, unique episode task IDs, schema-valid task YAML and initial/final state snapshots, object-shaped state diffs, structurally valid report Markdown plus summary/CSV/taxonomy artifacts that agree with `results.json`, valid Playwright trace ZIP, WebM video, PNG screenshots, and expected browser/model events with schema-valid usable payloads in `trace.jsonl`. `scripts/final_acceptance.sh all support_v0` passed with OpenRouter, including keyed smoke, full keyed `support_v0`, run assertions, and Docker smoke. The full suite run `runs/2026-05-29_18-09-39-346573` completed 50/50 episodes with `react-browser`, model calls, browser artifacts, report artifacts, and an 80% benchmark pass rate; Docker runtime smoke passed with OrbStack running, including API/web health checks, seeded customer inspection, Vite shell validation, compose service status, and teardown.
