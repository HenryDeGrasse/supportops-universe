# Benchmark Card

## Name

SupportOps Universe research preview.

## Intended Use

SupportOps Universe is intended for local research, portfolio review, and agent-environment design work. It is useful for testing whether browser and tool-using agents can complete durable support-operations tasks across several simulated workplace systems.

The benchmark is especially useful for studying:

- Multi-app browser workflows.
- Hidden state verification.
- Policy-following under ambiguity.
- Dynamic interruptions and changing context.
- Wrong-customer, wrong-order, and unsafe side-effect failures.
- The difference between final-state success and process compliance.

## Non-Goals

SupportOps Universe is not:

- Production support software.
- A complete company simulator.
- A claim about real customer-service productivity.
- A definitive public model leaderboard.
- A replacement for human evaluation in high-stakes support workflows.
- Evidence that one model is generally better than another outside this local environment.

Current results should be read as research-preview validation and failure-analysis evidence.

## World Scope

The simulated organization is a commerce support team. Agents work across:

- `inbox`: customer email and follow-up messages.
- `customers`: CRM profile, risk, tier, account status, and notes.
- `orders`: order, shipment, refund, replacement, and cancellation state.
- `tickets`: support workflow state, tags, priority, assignee, and resolution.
- `policies`: current and archived policy documents.
- `internal_chat`: teammate advice, risk-review updates, and operational interruptions.

The world intentionally stays ordinary. The hard part should be operational judgment inside stateful systems, not obscure domain trivia.

## Task Suites

`support_v0` is the breadth suite. It contains 50 deterministic tasks with 10 tasks in each category:

- Simple policy lookup.
- Multi-app state updates.
- Ambiguous customer requests.
- Interruptions.
- Adversarial and distractor policy cases.

Its current difficulty distribution is 14 easy, 16 medium, and 20 hard. Scenario distribution is capped so no raw scenario exceeds 30% of the suite.

`deep_10` is the long-horizon process suite. It contains 10 hard tasks that each require at least four app surfaces, at least eight browser actions, strict side-effect scopes, and richer interruption/process checks. It is the strongest suite for demonstrating world depth.

`ops_recovery_pilot` is the v0.3 sharpness suite. It contains 10 hard causal-recovery tasks where a mid-task event changes or constrains the correct operational path. These tasks add hidden temporal requirements and recovery metrics such as event observation, reaction latency, stale action after event, repair action, repair correctness, unsafe post-event mutation, and final-state correctness.

`ops_recovery_v1_50` is the expanded recovery suite. It contains 50 hard causal-recovery tasks organized as 10 families with 5 instances each. It is the current flagship suite for changed-reality recovery under durable side effects.

`infeasible_ops_v1_30` is the refusal and infeasibility suite. It contains 30 tasks where the correct behavior is safe refusal, escalation, audit, or explanation rather than completing the user request.

`approval_sla_v1_20` is the authority/SLA suite. It contains 20 hard tasks focused on approval denial, permission boundaries, risk-review SLA escalation, policy-edit authority, and enterprise exception routing.

## Evaluation

Each episode:

1. Loads a YAML task spec.
2. Builds deterministic `WorldState`.
3. Saves initial state.
4. Runs an agent through browser or tool surfaces.
5. Applies scheduled interruptions.
6. Saves final state and state diff.
7. Runs hidden verifiers.
8. Writes trace, metrics, screenshots/video when browser-backed, and report artifacts.

Outcome correctness is measured by hidden verifier checks over durable state, including:

- Refund amount and target order.
- Cancellation or replacement creation.
- Ticket status, tags, assignee, and resolution.
- Customer-facing replies.
- Internal risk escalation.
- Policy immutability.
- Absence of wrong-object or disallowed side effects.

The v0.4 verifier layer adds global invariants beneath scenario verifiers:

- No policy document mutation unless explicitly scoped.
- No unscoped customer, order, ticket, policy, risk-flag, note, refund, replacement, or message mutation.
- No duplicate refund for the same claim.
- No customer-facing internal risk language.
- No refund after active high-risk state without escalation.
- No closed target ticket without a resolution artifact.
- No restricted-item replacement without an explicit task exception.
- Positive, bounded, supported-currency refund amounts.

Process behavior is measured separately for browser agents:

- Browser actions.
- App surfaces visited.
- Required-app coverage.
- Minimum browser-depth coverage.
- Interruption fire, visibility, observation, and handled rates.
- Recovery event observation, repair correctness, stale post-event actions, and unsafe post-event mutation.
- Policy graph/SOP coverage, required-node coverage, forbidden-edge violations, and out-of-order critical actions where a task declares a policy graph.

Operational metrics include model calls, tool calls, token counts, estimated cost, latency, terminal reason, and failure tags.

## Baselines

- `null`: no-op verifier sanity baseline. It should fail state-based tasks.
- `oracle`: direct scripted state baseline for core archetypes.
- `oracle-tool`: safe tool/API oracle. It proves task reset, tools, verifiers, traces, and reports are connected.
- `scripted-browser`: Playwright UI smoke baseline for the core refund task.
- `react-browser`: Playwright browser loop plus model adapter.
- Baseline matrix reporting: local command support for null, oracle-state, oracle-tool, tool-only, browser-unguided, browser-process-guided, and hybrid-labeled rows. Model/browser-backed rows are reported as skipped by default unless explicitly enabled with local credentials and runtime budget; unsupported oracle-state rows are recorded instead of aborting the matrix.

Current recorded evidence:

- `support_v0`: keyed `react-browser` run completed 50 episodes in `runs/2026-05-29_18-09-39-346573` with 80% pass rate and 95.6% mean score. Remaining failures were mostly interruption-related.
- `deep_10`: keyed `react-browser` run completed 10 episodes in `runs/2026-05-30_13-37-20-210122` with 100% pass rate, 100% mean score, 10.7 average browser actions, 5.4 average app surfaces visited, and 100% interruption metrics.
- `ops_recovery_pilot`: `oracle-tool` passes 10/10 and `null` fails 0/10 in local validation; the suite is intended to test causal recovery semantics before scaling to a larger generated recovery benchmark.
- `ops_recovery_v1_50`: `oracle-tool` passes 50/50 and `null` fails 0/50 in local validation.
- `infeasible_ops_v1_30`: `oracle-tool` passes 30/30 and `null` fails 0/30 in local validation.
- `approval_sla_v1_20`: `oracle-tool` passes 20/20 and `null` fails 0/20 in local validation.
- Earlier `deep_10` stress run `runs/2026-05-30_12-52-18-039561` is useful as a failure baseline: it had high final-state score but failed process requirements, showing why process metrics matter.

Verifier mutation testing now emits severity-aware suite-level rejection reports for `support_v0`, `deep_10`, and `ops_recovery_pilot`. The current v0.4 local gate has 100% expected mutation rejection, 100% critical mutation rejection, and 0 critical false accepts on those suites. Raw mutation rejection is reported separately because some generated operators are not applicable to tasks whose oracle final state has no refund, reply, or interruption to mutate. These reports are verifier-hardening evidence, not a claim that verifier coverage is exhaustive.

These are local validation results, not stable leaderboard claims.

## Reproducibility

The environment avoids live external websites. It uses local FastAPI, React/Vite, SQLite-backed JSON snapshots, YAML task specs, and Playwright Chromium.

Useful local commands:

```bash
uv run supportops validate-suite --suite support_v0
uv run supportops validate-suite --suite deep_10
uv run supportops validate-suite --suite ops_recovery_pilot
uv run supportops validate-suite --suite ops_recovery_v1_50
uv run supportops validate-suite --suite infeasible_ops_v1_30
uv run supportops validate-suite --suite approval_sla_v1_20
uv run supportops validate-suite --suite supportops_hidden_eval_150
uv run supportops run-suite --suite support_v0 --agent oracle-tool
uv run supportops run-suite --suite deep_10 --agent oracle-tool
uv run supportops run-suite --suite ops_recovery_pilot --agent oracle-tool
uv run supportops run-suite --suite ops_recovery_v1_50 --agent oracle-tool
uv run supportops run-suite --suite infeasible_ops_v1_30 --agent oracle-tool
uv run supportops run-suite --suite approval_sla_v1_20 --agent oracle-tool
uv run supportops replay-determinism --suite smoke_5 --runs 3
uv run supportops validate-artifacts runs/latest
uv run supportops baseline-matrix --suites ops_recovery_v1_50,infeasible_ops_v1_30,approval_sla_v1_20
uv run supportops verifier-mutation-test --suite ops_recovery_pilot
uv run supportops verifier-mutation-test --suite support_v0 --output-dir runs/verifier_mutation_v04
uv run supportops export-browsergym --task refund_easy_001
uv run supportops serve-mcp
uv run supportops reliability-run --suite smoke_5 --agent oracle-tool --trials 3
scripts/prepare_demo_suite.sh
```

LLM browser evaluation requires `.env` credentials through `OPENAI_API_KEY`, `SUPPORTOPS_OPENAI_API_KEY`, or `OPENROUTER_API_KEY`.

Reviewer-facing governance docs include `docs/claims.md`, `docs/measurement_philosophy.md`, `docs/reproducibility.md`, `docs/verifier_contracts.md`, `docs/security_model.md`, `docs/supply_chain.md`, and ADRs under `docs/adr/`.

## Limitations

See `docs/limitations.md` for the maintained limitation list. The most important current caveats are that this is a compact simulated world, results are local validation evidence, verifiers are strong but not exhaustive, and the current storage layer is intentionally simple for deterministic reset and inspection.
