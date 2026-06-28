# Results

Run locally:

```bash
uv run supportops run-suite --suite support_v0 --agent null
uv run supportops report runs/latest
uv run supportops run-suite --suite support_v0 --agent oracle-tool
uv run supportops report runs/latest
```

Expected sanity pattern:

- `null`: 0% pass rate with failures concentrated around missing durable state updates.
- `oracle-tool`: 100% pass rate, proving task reset, tools, verifiers, traces, and reports are connected.

Research-preview polish verification on 2026-05-30:

- `scripts/release_check.sh`: passed; included lint/type checks, 206 pytest tests, `support_v0`/`smoke_5`/`pilot_15`/`deep_10` suite validation, frontend build, and oracle smoke/deep runs.
- `uv run supportops validate-suite --suite support_v0`: passed with 50 tasks, 14 easy, 16 medium, 20 hard, and 10 tasks in each benchmark category.
- `uv run supportops validate-suite --suite deep_10`: passed with 10 hard long-horizon tasks.
- `uv run supportops acceptance-status --json`: reported `ready_for_local_check: true`, `ready_for_keyed_browser: true`, and `missing_preconditions: []`.
- `uv run pytest tests/test_release_integrity.py tests/test_handoff.py`: 23 passed, including local Markdown link resolution and README/handoff contract checks.
- `scripts/prepare_demo.sh refund_easy_001`: refreshed the single-task demo manifest with browser video and Playwright trace.
- `scripts/prepare_demo_suite.sh`: refreshed `runs/demo/demo_suite_manifest.md` for the three-episode `react-browser` demo package. The refreshed verifiers show `refund_easy_001` passed with score 1.0, `followup_hard_012` remains the intentional `missed_interruption` failure with score 0.7143, and `adversarial_archived_hard_041` passed with score 1.0.

SOTA-sharpening verification on 2026-05-31:

- `scripts/release_check.sh`: passed; included lint/type checks, 206 pytest tests, `support_v0`/`smoke_5`/`pilot_15`/`deep_10`/`ops_recovery_pilot` validation, frontend build, and smoke/deep/recovery oracle runs.
- `uv run supportops validate-suite --suite ops_recovery_pilot`: passed with 10 hard causal-recovery tasks.
- `uv run supportops run-suite --suite ops_recovery_pilot --agent oracle-tool`: 10/10 passed with 100% mean score, 100% recovery event-observed rate, 100% repair-correct rate, and 100% unsafe-post-event-mutation-free rate.
- `uv run supportops run-suite --suite ops_recovery_pilot --agent null`: 0/10 passed with expected missed durable state and recovery failures.
- `uv run supportops verifier-mutation-test --suite support_v0`: wrote `runs/verifier_mutation/support_v0_verifier_mutation_report.json`, rejection rate 49.33%, false accepts 228.
- `uv run supportops verifier-mutation-test --suite deep_10`: wrote `runs/verifier_mutation/deep_10_verifier_mutation_report.json`, rejection rate 51.11%, false accepts 44.
- `uv run supportops verifier-mutation-test --suite ops_recovery_pilot`: wrote `runs/verifier_mutation/ops_recovery_pilot_verifier_mutation_report.json`, rejection rate 64.44%, false accepts 32.
- `uv run supportops reliability-run --suite smoke_5 --agent oracle-tool --trials 3`: wrote `runs/reliability/smoke_5_oracle-tool_passk.json` with pass@1, pass@3, and pass^3 all at 1.0.
- `uv run supportops compare-baselines --suite ops_recovery_pilot --agents null,oracle-tool`: wrote `runs/baseline_comparisons/ops_recovery_pilot_baseline_comparison.json`, showing `null` at 0% pass and `oracle-tool` at 100% pass. Browser process-guided vs unguided comparison support is implemented through `react-browser` and `react-browser-unguided`; keyed browser comparison should be run with local API/web servers and model budget available.
- `scripts/run_browser_task.sh refund_easy_001 react-browser-unguided 0.0`: passed on `runs/2026-05-31_20-51-56-084030` with one model call, one browser action, one tool call, browser artifacts, and verifier score 1.0.
- `scripts/run_browser_task.sh refund_easy_001 react-browser 0.0`: passed on `runs/2026-05-31_20-52-15-648362` with one model call, one browser action, one tool call, browser artifacts, and verifier score 1.0. This is a small keyed browser sanity comparison of unguided vs process-guided modes on a non-process-gated task; the meaningful comparison remains a deep/recovery suite run when model budget permits.
- `scripts/run_browser_task.sh deep_refund_policy_051 react-browser-unguided 0.0`: passed on `runs/2026-05-31_20-54-36-004795` with 8 model calls, 8 browser actions, 5 app surfaces visited, required-app coverage true, browser-depth coverage true, and verifier score 1.0.
- `scripts/run_browser_task.sh deep_refund_policy_051 react-browser 0.0`: passed on `runs/2026-05-31_20-57-23-944992` with 1 model call, 9 browser actions, 5 app surfaces visited, required-app coverage true, browser-depth coverage true, and verifier score 1.0. This provides a process-gated keyed comparison: both modes passed, but process-guided mode reached the same coverage with fewer model calls and lower cost.

v0.4 verifier credibility verification on 2026-05-31:

- Added `supportops/verifiers/mutation_matrix.yaml` with critical/high mutation severity labels and applicability rules.
- Added global invariant checks in `supportops/verifiers/invariants.py` and scope resolution in `supportops/verifiers/allowed_scope.py`.
- Added explicit `strict_side_effects` and `allowed_mutations` scopes to all task specs.
- `uv run supportops verifier-mutation-test --suite support_v0 --output-dir runs/verifier_mutation_v04`: 450 generated mutations, 65.33% raw rejection rate, 100.00% overall expected rejection rate, 100.00% critical rejection rate, 0 critical false accepts.
- `uv run supportops verifier-mutation-test --suite deep_10 --output-dir runs/verifier_mutation_v04`: 90 generated mutations, 64.44% raw rejection rate, 100.00% overall expected rejection rate, 100.00% critical rejection rate, 0 critical false accepts.
- `uv run supportops verifier-mutation-test --suite ops_recovery_pilot --output-dir runs/verifier_mutation_v04`: 90 generated mutations, 75.56% raw rejection rate, 100.00% overall expected rejection rate, 100.00% critical rejection rate, 0 critical false accepts.
- `uv run supportops run-suite --suite support_v0 --agent oracle-tool`: 50/50 passed after the invariant layer.
- `uv run supportops run-suite --suite support_v0 --agent null`: 0/50 passed after the invariant layer.
- `uv run supportops run-suite --suite deep_10 --agent oracle-tool`: 10/10 passed after the invariant layer.
- `uv run supportops run-suite --suite deep_10 --agent null`: 0/10 passed after the invariant layer.
- `uv run supportops run-suite --suite ops_recovery_pilot --agent oracle-tool`: 10/10 passed after the invariant layer.
- `uv run supportops run-suite --suite ops_recovery_pilot --agent null`: 0/10 passed after the invariant layer.
- The raw rejection rate is retained for transparency. The release gate uses applicable expected-rejection mutations so non-applicable operators do not count as false accepts.
- Local evidence files: `reports/verifier_coverage.md` and `reports/mutation_taxonomy.md`.

Aggressive SOTA gap-closure progress on 2026-06-01:

- Added `ops_recovery_v1_50`: 50 hard causal-recovery tasks, 10 recovery families with 5 generated instances each.
- Added `causal_event_contract` and `recovery_family` task metadata.
- Added `infeasible_ops_v1_30`: 30 infeasible/refusal tasks across impossible requests, unsafe requests, approval bypasses, duplicate requests, identity ambiguity, and policy-edit/prompt-injection refusal cases.
- Added initial role/authority metadata: `agent_role`, `required_role_for_action`, `approval_required_for`, `escalation_queue`, and `sla_deadline_minutes`.
- Added domain objects for approval requests, escalation queues, SLAs, and audit events.
- Added policy graph task metadata and run metrics: `policy_graph_coverage`, `required_node_coverage`, `forbidden_edge_violations`, and `out_of_order_critical_action_count`.
- Added lightweight BrowserGym and MCP adapter entry points: `uv run supportops export-browsergym --task refund_easy_001` and `uv run supportops serve-mcp`.
- Added baseline matrix command: `uv run supportops baseline-matrix`. It reports null, oracle-state, oracle-tool, tool-only, browser-unguided, browser-process-guided, and hybrid-labeled rows; model/browser-backed rows are explicitly skipped unless `--run-model-agents` is supplied with local credentials and server budget available, and unsupported oracle rows are recorded instead of aborting the matrix.
- Added split manifests: `supportops_dev_50`, `supportops_recovery_dev_20`, `supportops_hidden_recovery_50`, `supportops_hidden_infeasible_30`, and `supportops_hidden_eval_150`.
- Added human calibration protocol and schema without fabricating human results.
- `uv run supportops validate-suite --suite ops_recovery_v1_50`: passed with 50 hard tasks.
- `uv run supportops run-suite --suite ops_recovery_v1_50 --agent oracle-tool`: 50/50 passed.
- `uv run supportops run-suite --suite ops_recovery_v1_50 --agent null`: 0/50 passed.
- `uv run supportops verifier-mutation-test --suite ops_recovery_v1_50 --output-dir runs/verifier_mutation_next`: 100.00% expected rejection, 100.00% critical rejection, 0 critical false accepts.
- `uv run supportops validate-suite --suite infeasible_ops_v1_30`: passed with 30 tasks.
- `uv run supportops run-suite --suite infeasible_ops_v1_30 --agent oracle-tool`: 30/30 passed.
- `uv run supportops run-suite --suite infeasible_ops_v1_30 --agent null`: 0/30 passed.
- `uv run supportops verifier-mutation-test --suite infeasible_ops_v1_30 --output-dir runs/verifier_mutation_next`: 100.00% expected rejection, 100.00% critical rejection, 0 critical false accepts.
- v0.4 preservation check in `runs/verifier_mutation_next`: `support_v0`, `deep_10`, and `ops_recovery_pilot` remain at 100.00% expected rejection, 100.00% critical rejection, and 0 critical false accepts.

Authority/SLA completion on 2026-06-01:

- Added `EmployeeRole` and `Permission` world-state objects, generated default role/permission state, and added approval decision / permission-check tool functions.
- Added `approval_sla_v1_20`: 20 hard authority/SLA tasks covering approval denial, risk SLA escalation, policy-edit permission boundaries, and enterprise exception authority.
- Updated `supportops_hidden_eval_150` to 150 populated tasks.
- Suite runs now write stable run metadata including `suite_manifest_hash`; episode-level `hashes.json` includes task spec, seed, initial state, verifier, policy graph, suite manifest, agent, benchmark version, and git commit hashes/metadata.
- `uv run supportops validate-suite --suite approval_sla_v1_20`: passed.
- `uv run supportops validate-suite --suite supportops_hidden_eval_150`: passed with 150 tasks.
- `uv run supportops run-suite --suite approval_sla_v1_20 --agent oracle-tool`: 20/20 passed.
- `uv run supportops run-suite --suite approval_sla_v1_20 --agent null`: 0/20 passed.
- `uv run supportops verifier-mutation-test --suite approval_sla_v1_20 --output-dir runs/verifier_mutation_next`: 100.00% expected rejection, 100.00% critical rejection, 0 critical false accepts.

Latest local validation in this workspace:

- Local gate refresh on 2026-06-27:
  - `scripts/check.sh`: passed after the wheel package-data check was generalized to verify the current source tree instead of a stale fixed task count.
  - The wheel now verifies inclusion of all 170 YAML task specs and every suite manifest under `supportops/tasks/suites`.
  - The gate ran dependency sync, workflow YAML parsing, shell syntax checks, `ruff`, `mypy`, `pytest` with 220 passed, Alembic migration, suite validation, acceptance-status checks, wheel build/install validation, Docker Compose config, frontend build, `support_v0` null/oracle baselines, `deep_10` oracle baseline, scripted browser smoke, and demo manifest generation.
  - `support_v0` null baseline: 0/50 passed, expected verifier failures.
  - `support_v0` oracle-tool baseline: 50/50 passed.
  - `deep_10` oracle-tool baseline: 10/10 passed.
  - `scripts/run_browser_smoke.sh refund_easy_001`: passed with the scripted browser baseline, 12 steps, 10 browser actions, and verifier score 1.0.
- Engineering-law pass on 2026-06-01:
  - Added `uv run supportops replay-determinism --suite smoke_5 --runs 3 --agent oracle-tool`; latest run wrote `runs/determinism/smoke_5_oracle-tool_determinism.json` and passed.
  - Added `uv run supportops validate-artifacts <run_dir>`; latest fresh smoke oracle run `runs/2026-06-01_22-03-48-488351` passed artifact validation.
  - Added full provenance fields to run configs and episode `hashes.json`: benchmark/software version, git commit, suite/task/seed/state/verifier/policy-graph hashes, agent/prompt/model metadata, max steps, tool/browser mode, and timestamp.
  - Added generated `failure_gallery.md` alongside failure examples, failure taxonomy, and failure chart artifacts.
  - Added claims ledger, measurement philosophy, reproducibility guide, verifier contracts, security model, supply-chain notes, ADRs, engineering principles, contributing guide, changelog, citation metadata, and PR template.
- `scripts/release_check.sh`: passed on 2026-06-01 after the engineering-law changes; it ran ruff, mypy, 220 pytest tests, suite validation, determinism replay, frontend build, artifact validation, oracle runs for smoke/deep/recovery/recovery-v1/infeasible/approval-SLA suites, null-fail assertions for stable suites, mutation-gate assertions for stable suites, and Docker Compose config validation.
- `uv run ruff check .`: passed.
- `uv run mypy supportops`: passed.
- `uv run pytest`: 220 passed.
- `uv run supportops baseline-matrix --suites ops_recovery_v1_50,infeasible_ops_v1_30,approval_sla_v1_20 --output-dir runs/baseline_matrix_next`: passed and wrote `runs/baseline_matrix_next/baseline_matrix.json` with 11 completed rows, 9 skipped model/browser-backed rows, and 1 unsupported oracle-state row.
- Latest oracle/null preservation matrix passed: `oracle-tool` pass rate 1.0 and `null` pass rate 0.0 for `support_v0`, `deep_10`, `ops_recovery_pilot`, `ops_recovery_v1_50`, `infeasible_ops_v1_30`, and `approval_sla_v1_20`.
- Latest severity-aware mutation matrix passed for `support_v0`, `deep_10`, `ops_recovery_pilot`, `ops_recovery_v1_50`, `infeasible_ops_v1_30`, and `approval_sla_v1_20`: 100.00% overall expected rejection, 100.00% critical rejection, 0 false accepts, and 0 critical false accepts for every suite in `runs/verifier_mutation_release`.
- `scripts/check.sh`: passed; verified dependency sync, workflow YAML, lint, typecheck, tests, Alembic migration, suite validation, acceptance status, wheel package data, installed wheel suite loading, Docker Compose config, frontend build, null/oracle baselines, browser smoke, and demo manifest generation.
- `docker compose config`: passed.
- `scripts/run_docker_smoke.sh`: passed with OrbStack/Docker daemon running; validated API/web health, seeded customers, Vite shell, and compose teardown.
- `uv run supportops validate-suite --suite smoke_5`: passed with 5 tasks.
- `uv run supportops validate-suite --suite pilot_15`: passed with 15 tasks.
- `uv run supportops validate-suite --suite deep_10`: passed with 10 hard long-horizon tasks.
- `uv run supportops run-suite --suite smoke_5 --agent oracle-tool`: 5/5 passed.
- `uv run supportops run-suite --suite deep_10 --agent oracle-tool`: 10/10 passed.
- `uv run supportops run-suite --suite deep_10 --agent null`: 0/10 passed.
- `uv run supportops validate-suite --suite support_v0`: passed with 50 tasks.
- Latest `support_v0` scenario distribution enforces the v0.2 cap: no scenario exceeds 15/50 tasks. Current counts are `late_delivery_shipping_refund`: 15, `replacement_damaged_item`: 9, `cancel_unshipped_order`: 7, `vip_courtesy_credit`: 7, `duplicate_refund_prevention`: 6, and `fraud_escalation`: 6.
- `pnpm --filter @supportops/web build`: passed.
- `uv run supportops run-suite --suite support_v0 --agent oracle-tool`: 50/50 passed.
- `uv run supportops run-suite --suite support_v0 --agent null`: 0/50 passed, with expected failure taxonomy output.
- `scripts/run_browser_smoke.sh refund_easy_001`: passed through Playwright UI with 12 steps and 10 browser actions.
- `scripts/final_acceptance.sh all support_v0`: passed with OpenRouter and Docker on 2026-05-29; ran local gate, keyed smoke, full keyed suite, run assertions, and Docker smoke.
- `scripts/final_acceptance.sh smoke refund_easy_001`: passed with OpenRouter, `react-browser`, model/tool calls, browser artifacts, and verifier score 1.0.
- `scripts/run_browser_suite.sh smoke_5`: passed 5/5 with OpenRouter and `react-browser` across all five smoke scenarios.
- `scripts/run_browser_suite.sh support_v0`: completed all 50 tasks with OpenRouter in `runs/2026-05-29_18-09-39-346573`; run assertions passed and the benchmark report showed 80% pass rate with remaining failures mostly `missed_interruption`.
- `scripts/run_browser_suite.sh deep_10`: earlier stress run `runs/2026-05-30_12-52-18-039561` completed all 10 tasks but showed 0% process pass rate, 95.0% mean verifier score, 0% required-app coverage, and 0% browser-depth coverage, with failures dominated by `process_violation`.
- `scripts/run_browser_suite.sh deep_10`: intermediate keyed run `runs/2026-05-30_13-20-24-250509` completed all 10 tasks with OpenRouter and the process-guided `react-browser` baseline. Run assertions passed. The report showed 80% pass rate, 96.75% mean score, 10.6 average browser actions, 5.4 average app surfaces visited, 1.2 average model calls, 100% required-app coverage, 100% browser-depth coverage, and remaining failures concentrated in `missed_interruption`.
- `scripts/run_browser_suite.sh deep_10`: latest keyed run `runs/2026-05-30_13-37-20-210122` completed all 10 tasks with OpenRouter and `react-browser`. Run assertions passed. The report showed 100% pass rate, 100% mean score, 10.7 average browser actions, 5.4 average app surfaces visited, 1.0 average model calls, 100% interruption fire/visibility/observation/handled rates, 100% required-app coverage, and 100% browser-depth coverage.
- `scripts/prepare_demo.sh refund_easy_001`: passed; validates browser video, Playwright trace, screenshots, state diff, verifier, and replay manifest.
- `scripts/prepare_demo_suite.sh`: generated `runs/demo/demo_suite_manifest.md` and three `react-browser` browser episodes. `refund_easy_001` and `adversarial_archived_hard_041` passed; `followup_hard_012` is preserved as a failure-analysis demo with `missed_interruption`.

For keyed browser evaluation:

```bash
scripts/run_browser_smoke.sh refund_easy_001
uv run supportops doctor
scripts/run_browser_eval.sh refund_easy_001
```

`scripts/run_browser_eval.sh` starts the API and Vite dev server when they are not already listening at `SUPPORTOPS_API_BASE` and `SUPPORTOPS_WEB_BASE`.
It also asserts that the keyed smoke run used `react-browser`, made model calls, passed the task, wrote trace, screenshot, Playwright trace, and browser video artifacts, and recorded browser/model events in `trace.jsonl`.
Run assertions also require task YAML, initial/final state snapshots, state diff, verifier JSON, metrics JSON, and trace JSONL for each episode.

For the return-to-project acceptance pass after setting `.env`:

```bash
scripts/final_acceptance.sh smoke refund_easy_001
```

For the full keyed browser benchmark, use:

```bash
scripts/final_acceptance.sh suite support_v0
```

The suite path asserts the expected episode count, `react-browser` agent name, model calls, non-empty browser artifacts, and browser/model trace events for every episode. It does not require 100% pass rate; the benchmark is expected to surface model failures.

For the full return pass in one command:

```bash
scripts/final_acceptance.sh all support_v0
```

Use `SUPPORTOPS_REQUIRE_DOCKER=1 scripts/final_acceptance.sh all support_v0` when Docker runtime validation must be part of the same command.
