# SupportOps Universe

SupportOps Universe is a local research-preview benchmark for browser and tool-using support agents. It evaluates agents on durable world-state outcomes, policy compliance, refusal and infeasibility behavior, unsafe side effects, dynamic context recovery, and process requirements using hidden verifiers and reproducible task artifacts.

The benchmark simulates a support organization with an inbox, CRM, order database, ticket tracker, policy wiki, and internal chat. Agents are scored by hidden verifiers over deterministic world state, so the central question is not whether a model can write a plausible answer, but whether it can make the correct durable changes inside a changing workplace.

This repository is currently intended as a local portfolio and research artifact, not a public leaderboard or production support system. The useful story is:

- `support_v0`: a 50-task breadth suite covering policy lookup, multi-app state updates, ambiguous requests, interruptions, and adversarial policy distractors.
- `deep_10`: a 10-task long-horizon process suite where tasks declare required app surfaces, minimum browser-action depth, strict side-effect scopes, and interruption handling requirements.
- `ops_recovery_pilot`: a 10-task causal-recovery suite where mid-task events constrain or change the correct operational action.
- `ops_recovery_v1_50`, `infeasible_ops_v1_30`, and `approval_sla_v1_20`: next-phase suites for changed-reality recovery, safe refusal, authority boundaries, approval denial, and SLA escalation.
- Hidden verification: final state is checked for concrete outcomes such as refunds, replacements, cancellations, ticket updates, customer replies, policy immutability, risk escalation, and wrong-object side effects.
- Temporal and recovery checks: selected tasks verify post-event action safety, repair behavior, stale-action avoidance, and unsafe post-event mutation.
- Inspectable artifacts: each run can produce traces, screenshots, browser video, Playwright traces, state diffs, verifier results, metrics, and reports.

## 30-Second Review

If you are reviewing this as a research-engineering artifact:

1. Start with the [benchmark card](docs/benchmark_card.md) for intended use, suites, metrics, non-goals, and limitations.
2. Read the [technical report](docs/technical_report.md) for the environment, task lifecycle, verifier stack, baselines, and current results.
3. Check the maintained [results summary](docs/results.md), [claims ledger](docs/claims.md), [verifier coverage report](reports/verifier_coverage.md), and [mutation taxonomy](reports/mutation_taxonomy.md) for evidence behind the strongest claims.
4. Reproduce a local path with `scripts/check.sh`, or run the faster clone path in the Quickstart below.

Useful implementation entry points:

- Task examples: [refund_easy_001.yaml](supportops/tasks/specs/refund_easy_001.yaml), [followup_hard_012.yaml](supportops/tasks/specs/followup_hard_012.yaml), [adversarial_archived_hard_041.yaml](supportops/tasks/specs/adversarial_archived_hard_041.yaml).
- Suite manifests: [support_v0.yaml](supportops/tasks/suites/support_v0.yaml), [deep_10.yaml](supportops/tasks/suites/deep_10.yaml), [ops_recovery_v1_50.yaml](supportops/tasks/suites/ops_recovery_v1_50.yaml), [infeasible_ops_v1_30.yaml](supportops/tasks/suites/infeasible_ops_v1_30.yaml), [approval_sla_v1_20.yaml](supportops/tasks/suites/approval_sla_v1_20.yaml).
- Verifier examples: [invariants.py](supportops/verifiers/invariants.py), [temporal.py](supportops/verifiers/temporal.py), [mutation_matrix.yaml](supportops/verifiers/mutation_matrix.yaml), [late_delivery_refund_verifier.py](supportops/verifiers/family/late_delivery_refund_verifier.py), [infeasible_refusal_verifier.py](supportops/verifiers/family/infeasible_refusal_verifier.py).
- Artifact examples and regeneration commands: [demo walkthrough](docs/demo_walkthrough.md), [example trace](docs/example_trace.md), [reproducibility guide](docs/reproducibility.md).

## AI Safety Relevance

SupportOps is aimed at evaluations and scalable oversight for long-horizon tool-using LLM agents. It tests failure modes that often do not appear in a final text answer: unsafe tool calls, wrong-object mutations, stale actions after context changes, policy violations, refusal failures, authority-boundary violations, and process traces that look plausible while leaving unsafe durable state behind.

The project is not a claim to solve alignment or establish a public model leaderboard. It is a local benchmark environment for making agent failures concrete, reproducible, and inspectable through hidden state verifiers, mutation-tested verifier coverage, process metrics, state diffs, traces, screenshots, videos, and Playwright traces.

## Evidence Snapshot

Latest maintained local validation is summarized in [docs/results.md](docs/results.md). The strongest reviewable evidence is:

- `uv run pytest`: 220 passed in the latest recorded release check.
- Stable suites validate locally: `support_v0`, `deep_10`, `ops_recovery_pilot`, `ops_recovery_v1_50`, `infeasible_ops_v1_30`, and `approval_sla_v1_20`.
- `oracle-tool` passes and `null` fails the stable suites, which is the basic sanity check that verifiers are connected to durable state changes.
- Severity-aware mutation reports show 100% expected mutation rejection, 100% critical mutation rejection, and 0 critical false accepts on the current mutation matrix for the maintained target suites.
- Keyed `react-browser` evidence includes an 80% pass rate on `support_v0` and a 100% pass rate on `deep_10` in the recorded local runs. These are local validation results, not leaderboard claims.

For the research-preview polish plan, see [docs/research_preview_polish_plan.md](docs/research_preview_polish_plan.md). For an interview-style deep prep sheet on how the system works and why this kind of world-building matters for LLM research, see [docs/interview_prep_sheet.md](docs/interview_prep_sheet.md).

## Reviewer Path

For a quick local review, read these in order:

1. [docs/benchmark_card.md](docs/benchmark_card.md)
2. [docs/technical_report.md](docs/technical_report.md)
3. [docs/results.md](docs/results.md)
4. [docs/demo_walkthrough.md](docs/demo_walkthrough.md)
5. [docs/reproducibility.md](docs/reproducibility.md)
6. [docs/limitations.md](docs/limitations.md)
7. [docs/world_bible.md](docs/world_bible.md)
8. [docs/interview_prep_sheet.md](docs/interview_prep_sheet.md)

## Quickstart

```bash
scripts/bootstrap.sh
```

`scripts/bootstrap.sh` creates an ignored local `.env` from `.env.example` if it is missing.
On a fresh checkout, keep `.env` uncommitted and fill one model-provider key only when you want keyed browser runs.
Fill `OPENAI_API_KEY`, `SUPPORTOPS_OPENAI_API_KEY`, or `OPENROUTER_API_KEY` before keyed browser runs.
To verify the file structure before filling values:

```bash
just env-check
# or, without just:
uv run supportops acceptance-status --strict-env
```

Full local sanity check:

```bash
scripts/check.sh
```

Optional explicit SQLite migration:

```bash
uv run alembic upgrade head
```

Optional Docker self-host preflight:

```bash
uv run supportops doctor --include-docker
docker compose config
scripts/run_docker_smoke.sh
```

Optional git hooks:

```bash
uv run pre-commit install
uv run pre-commit run --all-files
```

After setting `.env`, verify browser-agent readiness:

```bash
just keyed-check
# or, without just:
scripts/keyed_check.sh
scripts/run_browser_eval.sh refund_easy_001
```

`scripts/run_browser_eval.sh` and `scripts/run_browser_suite.sh` run `supportops acceptance-status --strict-env` and `supportops doctor --strict` before starting servers, so direct keyed runs fail fast if `.env`, credentials, or local browser tooling are missing.
`uv run supportops acceptance-status --include-docker --json` includes `missing_preconditions`, which should be empty before the complete return pass can run.

Final acceptance path after filling `.env`:

```bash
scripts/final_acceptance.sh smoke refund_easy_001
```

For a full keyed browser benchmark run:

```bash
scripts/final_acceptance.sh suite support_v0
```

For the complete return pass in one command:

```bash
just acceptance
# or, without just:
scripts/final_acceptance.sh all support_v0
```

This runs the keyed smoke, full keyed suite, and Docker smoke when the Docker daemon is available.
To require Docker as part of the same command, run:

```bash
just acceptance-docker
# or, without just:
SUPPORTOPS_REQUIRE_DOCKER=1 scripts/final_acceptance.sh all support_v0
```

The keyed browser scripts assert that each episode used `react-browser`, made model calls, and wrote trace/video/browser artifacts. The smoke path additionally requires the target task to pass.
See [docs/handoff.md](docs/handoff.md) for the exact return checklist.
See [docs/completion_audit.md](docs/completion_audit.md) for the requirement-to-evidence audit.
See [docs/design.md](docs/design.md) for the benchmark design model.
See [docs/release_checklist.md](docs/release_checklist.md) for the v0.1 publish checklist.
See [docs/architecture.md](docs/architecture.md) for the episode/data-flow diagram.
See [docs/next_build_plan.md](docs/next_build_plan.md) for the recommended v0.2 research and portfolio polish plan.
See [docs/world_bible.md](docs/world_bible.md) for the simulated company, policy, role, and event model.
See [docs/demo_walkthrough.md](docs/demo_walkthrough.md) for the portfolio-facing demo structure.
See [docs/benchmark_card.md](docs/benchmark_card.md) for intended use, non-goals, suites, metrics, and limitations.

Run the backend:

```bash
uv run supportops dev
```

Run the frontend in another terminal:

```bash
pnpm --filter @supportops/web dev
```

Open `http://localhost:5173/customers`.

Or start the full seeded local app stack with one command:

```bash
scripts/dev.sh
```

For the containerized path, start Docker Desktop or OrbStack, then run:

```bash
scripts/run_docker_smoke.sh
```

Prepare a short demo package from the scripted browser smoke path:

```bash
scripts/prepare_demo.sh refund_easy_001
scripts/prepare_demo_suite.sh
```

These commands write local demo manifests with links to browser video, Playwright trace, screenshots, state diff, verifier result, and replay commands. The three-episode portfolio demo is described in [docs/demo_walkthrough.md](docs/demo_walkthrough.md).

## Benchmark Loop

```bash
uv run supportops run-one --task refund_easy_001 --agent null
uv run supportops run-one --task refund_easy_001 --agent oracle
uv run supportops run-one --task refund_easy_001 --agent oracle-tool
uv run supportops seed --task refund_easy_001
uv run supportops run-suite --suite smoke_5 --agent oracle-tool
uv run supportops validate-suite --suite deep_10
uv run supportops run-suite --suite deep_10 --agent oracle-tool
uv run supportops validate-suite --suite ops_recovery_pilot
uv run supportops run-suite --suite ops_recovery_pilot --agent oracle-tool
uv run supportops report runs/latest
uv run supportops validate-suite --suite support_v0
uv run supportops run-suite --suite support_v0 --agent null --parallel 4
uv run supportops report runs/latest
uv run supportops assert-run runs/latest --min-episodes 50
uv run supportops verifier-mutation-test --suite ops_recovery_pilot
uv run supportops reliability-run --suite smoke_5 --agent oracle-tool --trials 3
uv run supportops compare-baselines --suite ops_recovery_pilot --agents null,oracle-tool
```

The `smoke_5` suite is the quick clone-and-run path. The null agent should fail state-based verifiers. `oracle-tool` should pass the full `support_v0` suite and proves the environment/verifier loop.
The `ops_recovery_pilot` suite is the local v0.3 sharpness path for causal interruption/recovery semantics before scaling task count.

## Environment Variables

Only `.env` values are expected before full LLM browser testing:

```bash
OPENAI_API_KEY=
SUPPORTOPS_OPENAI_API_KEY=
OPENROUTER_API_KEY=
SUPPORTOPS_MODEL=gpt-5-mini
SUPPORTOPS_DATABASE_URL=sqlite:///supportops.db
SUPPORTOPS_API_BASE=http://127.0.0.1:8000
SUPPORTOPS_WEB_BASE=http://127.0.0.1:5173
VITE_API_BASE=
VITE_PROXY_API_TARGET=http://127.0.0.1:8000
SUPPORTOPS_INPUT_COST_PER_MILLION_TOKENS=0.25
SUPPORTOPS_OUTPUT_COST_PER_MILLION_TOKENS=2.00
```

Install Playwright Chromium if it is missing:

```bash
uv run playwright install chromium
```

The LLM browser agent uses the OpenAI Responses API through the official Python SDK for OpenAI keys. With `OPENROUTER_API_KEY`, it uses OpenRouter's OpenAI-compatible Chat Completions endpoint. Without `OPENAI_API_KEY`, `SUPPORTOPS_OPENAI_API_KEY`, or `OPENROUTER_API_KEY`, it exits cleanly and records the missing-key condition in `trace.jsonl`.
The default `SUPPORTOPS_MODEL=gpt-5-mini` and cost values match the current OpenAI docs at the time of this handoff; adjust them if you choose a different model.

Browser-backed runs write `screenshots/`, `browser_trace.zip`, and `browser_video.webm` under each episode directory for debugging and demo capture.
Each run also writes `config.json`, `results.json`, `metrics.csv`, `summary.json`, and `report.md` under `runs/latest`.

The web app uses relative `/api` calls by default through the Vite dev proxy. Vite is configured to read `VITE_*` values from the repo-root `.env`. Set `VITE_API_BASE` only when serving the frontend separately from the API proxy. Local dev and browser scripts start uvicorn/Vite from `SUPPORTOPS_API_BASE` and `SUPPORTOPS_WEB_BASE`; they export `VITE_PROXY_API_TARGET` from `SUPPORTOPS_API_BASE` when it is not already set. Docker Compose sets `VITE_PROXY_API_TARGET=http://api:8000`.

Admin/dev API routes under `/api/admin/*` are hidden from normal browser access. Direct API debugging must include:

```bash
curl -H 'X-SupportOps-Admin: true' http://127.0.0.1:8000/api/admin/state
```

## Agent Modes

- `null`: no-op baseline for verifier sanity.
- `oracle`: direct scripted state mutation baseline.
- `oracle-tool`: safe tool/API-mode oracle using support tools such as `issue_refund`, `update_ticket`, and `send_email`.
- `scripted-browser`: Playwright UI smoke baseline for the core refund task.
- `react-browser`: Playwright browser loop plus model adapter. Requires API/web servers and OpenAI or OpenRouter credentials.
- `react-browser-unguided`: same model-backed browser loop with process-guided app-surface/depth padding disabled, intended for process-guided vs unguided comparison runs.
