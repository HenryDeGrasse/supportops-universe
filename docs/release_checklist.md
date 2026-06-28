# v0.1 Release Checklist

Use this before publishing or sharing the repo.

## Local Gate

```bash
scripts/check.sh
scripts/release_check.sh
uv run supportops acceptance-status --include-docker
uv run supportops replay-determinism --suite smoke_5 --runs 3
uv run supportops run-suite --suite smoke_5 --agent oracle-tool
uv run supportops validate-artifacts runs/latest
```

Expected local status:

- `ready_for_local_check: true`
- `support_v0_tasks: true`
- `support_v0_valid: true`
- `smoke_5_tasks: true`
- `smoke_5_valid: true`
- `pilot_15_tasks: true`
- `pilot_15_valid: true`
- `deep_10_tasks: true`
- `deep_10_valid: true`

## Quick Clone Path

```bash
uv run supportops run-suite --suite smoke_5 --agent oracle-tool
uv run supportops run-suite --suite deep_10 --agent oracle-tool
uv run supportops report runs/latest
uv run supportops replay runs/latest/episodes/refund_easy_001
```

Expected: 5/5 pass for `oracle-tool`, report generated, trace replayable.

Engineering-law gates:

- Determinism replay passes for `smoke_5`.
- `validate-artifacts` passes on a fresh oracle run.
- `null` pass rate is 0 on stable suites.
- `oracle-tool` pass rate is 1 on stable suites.
- Critical mutation rejection is 100% and critical false accepts are 0 on stable mutation reports.
- Run config and episode `hashes.json` include benchmark/software version, git commit, suite/task/seed/state/verifier/policy-graph hashes, agent/prompt/model metadata, max steps, tool/browser mode, and timestamp fields.

## Demo Package

```bash
scripts/prepare_demo.sh refund_easy_001
scripts/prepare_demo_suite.sh
```

Expected artifacts:

- `runs/latest/episodes/refund_easy_001/demo_manifest.md`
- `runs/demo/demo_suite_manifest.md`
- `browser_video.webm`
- `browser_trace.zip`
- screenshots
- state diff
- verifier result

## Keyed Browser Acceptance

After setting `.env` with `OPENAI_API_KEY`, `SUPPORTOPS_OPENAI_API_KEY`, or `OPENROUTER_API_KEY`:

```bash
scripts/final_acceptance.sh smoke refund_easy_001
scripts/final_acceptance.sh suite support_v0
scripts/final_acceptance.sh all support_v0
SUPPORTOPS_REQUIRE_DOCKER=1 scripts/final_acceptance.sh all support_v0
```

The smoke path must pass `refund_easy_001`. The suite path must write model calls and browser artifacts for every task; it does not require 100% model pass rate.
The final acceptance script validates the requested task and suite before running expensive local/keyed gates. The `all` path runs smoke, suite, and Docker smoke when Docker is available. Set `SUPPORTOPS_REQUIRE_DOCKER=1` to fail before the full local gate and long keyed browser runs when Docker is unavailable.

## Docker Acceptance

After starting Docker Desktop or OrbStack:

```bash
scripts/run_docker_smoke.sh
```

Expected: API health, web health, seeded customers, Vite shell, and healthy compose services.
If ports `8000` or `5173` are already occupied by local dev servers, the script fails before `docker compose up` and tells you what to stop.

## Public Story Assets

- Architecture diagram: `docs/architecture.md`
- Design model: `docs/design.md`
- Benchmark card: `docs/benchmark_card.md`
- Technical report: `docs/technical_report.md`
- Limitations: `docs/limitations.md`
- Claims ledger: `docs/claims.md`
- Measurement philosophy: `docs/measurement_philosophy.md`
- Reproducibility: `docs/reproducibility.md`
- Verifier contracts: `docs/verifier_contracts.md`
- Security model: `docs/security_model.md`
- Supply chain: `docs/supply_chain.md`
- Example trace: `docs/example_trace.md`
- Launch thread draft: `docs/launch_thread.md`
- Latest validation: `docs/results.md`
