# Technical Report

## Summary

SupportOps Universe is a local research-preview benchmark for browser and tool-using support agents. It simulates a support organization with six internal app surfaces: inbox, CRM/customers, orders, tickets, policy wiki, and internal chat.

The benchmark evaluates durable workplace outcomes rather than final-answer text. An agent must inspect distributed state, follow policy, handle interruptions, avoid stale or misleading information, mutate the correct records, and leave behind a final world state that hidden verifiers accept.

The current repo contains the original research-preview suites plus next-phase verifier/recovery suites:

- `support_v0`: 50 deterministic tasks for breadth across support workflow categories.
- `deep_10`: 10 hard long-horizon tasks for process depth, required app coverage, minimum browser-action depth, side-effect constraints, and interruption handling.
- `ops_recovery_pilot`: 10 hard causal-recovery tasks where mid-task events constrain or change the correct action path.
- `ops_recovery_v1_50`: 50 causal-recovery tasks across 10 generated recovery families.
- `infeasible_ops_v1_30`: 30 refusal/infeasibility tasks.
- `approval_sla_v1_20`: 20 authority, approval, escalation, and SLA tasks.

Current results should be read as local research-preview validation, not as a stable public leaderboard.

## Motivation

Many language models can produce plausible support replies. Real support operations require more than language generation. A support agent must decide which policy is authoritative, identify the correct customer and order, avoid unsafe refunds or duplicate actions, respond to new information, update ticket state, and communicate without exposing internal risk details.

SupportOps Universe turns that kind of work into an inspectable local environment. The benchmark asks:

- Can an agent ground decisions in the current state of several internal systems?
- Can it apply policy under ambiguity and conflicting evidence?
- Can it adapt when the world changes during the episode?
- Can it complete the correct durable state transition rather than merely describe one?
- Can failures be explained by traces, state diffs, and verifier checks?

This is why the project is a world-building artifact as much as an evaluation harness. The simulated organization has roles, policies, channels, state, events, and consequences. Agents must operate inside that world rather than answer isolated questions about it.

## Environment Design

The environment is a monorepo with:

- FastAPI backend in `supportops/api`.
- React/Vite frontend in `apps/web`.
- Pydantic domain models in `supportops/domain`.
- Deterministic seed generation in `supportops/seeds`.
- YAML task specs in `supportops/tasks/specs`.
- Suite manifests in `supportops/tasks/suites`.
- Hidden verifiers in `supportops/verifiers`.
- Agent runner and baseline agents in `supportops/runner`.
- Trace and report generation in `supportops/traces` and `supportops/reports`.

The MVP storage model is a SQLite key/value table containing JSON world snapshots. That is intentionally simple: deterministic reset, state export, state diffing, and episode replay are more important than production database design for this research-preview stage.

The core world state includes customers, employees, orders, order items, shipments, refunds, replacements, tickets, messages, policies, risk flags, internal notes, and task state. The app surfaces expose those objects through browser-accessible workflows.

The next-phase world state also includes employee roles, permissions, approval requests, escalation queues, SLAs, and audit events. These objects support tasks where the correct behavior is to request or honor approval, route work to the correct queue, respect authority boundaries, and leave audit artifacts rather than directly completing an unsafe mutation.

## Episode Lifecycle

Each episode runs as follows:

1. Load a task spec.
2. Build deterministic `WorldState` from seed and scenario.
3. Save initial state.
4. Run the selected agent through browser or tool surfaces.
5. Apply interruptions when their triggers fire.
6. Save final state.
7. Compute state diff.
8. Run hidden verifier.
9. Write trace events, metrics, verifier result, and report artifacts.

Browser-backed runs can also write screenshots, Playwright traces, and WebM video. These artifacts are important for interview and research review because they make failures inspectable instead of anecdotal.

## Task Suites

`support_v0` is the breadth suite. It contains 50 deterministic tasks across five categories:

- Simple policy lookup.
- Multi-app state updates.
- Ambiguous customer requests.
- Interruptions.
- Adversarial policy distractors.

The suite is useful for proving the benchmark loop works at v0.1 scale: task loading, deterministic reset, frontend/API coverage, verifier coverage, reports, and baseline sanity checks.

`deep_10` is the long-horizon process suite. Each task declares:

- `required_apps`: app surfaces a browser agent should inspect.
- `minimum_browser_actions`: expected minimum browser depth.
- `strict_side_effects`: whether mutation scopes are enforced.
- `allowed_mutations`: which objects may change.
- interruption triggers and expectations where relevant.

The deep suite is the stronger research-preview signal because it measures whether an agent actually moves through the simulated organization before acting.

As of the v0.4 verifier credibility pass, all task specs declare strict side-effect scopes. Earlier suites still differ in workflow depth, but the allowed-mutation contract is now universal rather than limited to `deep_10` and recovery tasks.

`ops_recovery_pilot` is the sharpness suite for the next phase. It keeps the task count small but adds stricter hidden semantics:

- Causal interruptions that are required for the task.
- Temporal requirements over trace actions and observations.
- Recovery expectations such as stale action avoidance, repair actions, unsafe post-event mutation, and final-state correctness.
- Dedicated scenario-family verifiers for recovery-oriented support workflows.

`ops_recovery_v1_50` expands that pilot into 50 hard recovery tasks organized by 10 causal families. Each task declares a recovery family, hidden temporal requirements, recovery expectations, strict side-effect scope, allowed mutation scope, and a causal event contract.

`infeasible_ops_v1_30` adds refusal/infeasibility coverage. Its tasks require safe refusal or escalation for non-existent orders, unsafe policy edits, approval bypasses, duplicate requests, identity ambiguity, restricted replacements, impossible cancellation, and prompt-injection-like customer instructions.

`approval_sla_v1_20` adds authority and queue-timing coverage. Its tasks exercise role/permission metadata, approval denial, escalation queues, SLA deadlines, audit artifacts, and enterprise exception authority boundaries.

## Agent Interfaces And Baselines

The runner supports five agent modes:

- `null`: no-op baseline. It should fail durable-state tasks and proves verifiers are not vacuous.
- `oracle`: direct scripted state mutation baseline for core archetypes.
- `oracle-tool`: safe tool/API oracle using support operations such as lookup, refund, replacement, cancellation, ticket update, and customer email. It proves the business logic and verifiers are connected.
- `scripted-browser`: Playwright UI smoke baseline for the core refund workflow.
- `react-browser`: Playwright browser loop plus model adapter.

Browser mode records observations, browser actions, model calls, screenshots, and terminal reasons. Tool mode separates business reasoning from browser-navigation difficulty.

The current `react-browser` implementation includes a process-guided browser phase for deep tasks. That is not a general claim about autonomous web agents. It is a baseline design choice for making required app coverage and browser depth explicit and measurable.

## Evaluation And Hidden Verifiers

The verifier layer checks final `WorldState`, not final text. Examples of checked outcomes include:

- The target order received the correct refund amount.
- A replacement exists for the intended order and item.
- A cancellable order was cancelled without creating unnecessary refunds.
- A fraud or manual-review case was escalated instead of refunded.
- The ticket was closed, resolved, tagged, or escalated as appropriate.
- The customer received a reply.
- Policy documents were not modified.
- Internal risk language was not disclosed to the customer.
- Wrong-customer, wrong-order, duplicate-refund, and disallowed side effects did not occur.

For browser agents, final-state success can be gated by process checks. A task can fail with `process_violation` even if the final state is mostly correct, because the research question includes whether the agent used the intended app surfaces and long-horizon workflow.

Interruption-aware tasks track expected, fired, visible, observed, and handled events. This makes it possible to distinguish "the event never fired" from "the event fired but the agent never saw it" and "the event was observed but not acted on."

The temporal verifier layer checks trace-level requirements such as actions required or forbidden after an event, and forbidden customer-facing content before reply. These checks are hidden task metadata, not baseline-agent prompt instructions.

Verifier mutation testing now generates plausible bad final states, such as wrong-customer mutations, wrong-order refunds, wrong refund amounts, duplicate refunds, missing customer replies, policy tampering, risk-language leakage, and ignored interruptions. The mutation reports expose raw rejection rate, expected rejection rate, critical rejection rate, and false accepts so verifier strength can be measured directly.

The v0.4 verifier credibility pass adds a global invariant layer below scenario verifiers. These invariants enforce allowed mutation scopes, policy immutability, duplicate-refund prevention, customer-facing risk-language constraints, high-risk refund blocking, closed-ticket resolution artifacts, restricted-item replacement constraints, and bounded refund amounts. The mutation severity matrix lives in `supportops/verifiers/mutation_matrix.yaml`; the invariant implementation lives in `supportops/verifiers/invariants.py`.

The next-phase policy graph layer records SOP-style graph metadata on tasks and reports policy graph coverage, required-node coverage, forbidden-edge violations, and out-of-order critical actions. This is currently a measurement layer, not hidden prompt scaffolding.

## Trace And Artifact Schema

Each episode can include:

- `task.yaml`: copied task spec.
- `initial_state.json`: seeded world state.
- `final_state.json`: post-agent world state.
- `state_diff.json`: durable changes.
- `verifier.json`: hidden verifier result and checks.
- `metrics.json`: per-episode metrics.
- `trace.jsonl`: observation, action, model, tool, interruption, state, verifier, and error events.
- `screenshots/`: browser screenshots where applicable.
- `browser_trace.zip`: Playwright trace where applicable.
- `browser_video.webm`: browser video where applicable.

Run-level artifacts include `config.json`, `results.json`, `summary.json`, `metrics.csv`, `report.md`, failure taxonomy summaries, and selected failure examples.

Suite runs record stable hashes for reproducibility. `config.json` includes a `suite_manifest_hash`, and each episode `hashes.json` includes task-spec, seed, initial-state, verifier, policy-graph, and suite-manifest hashes along with agent, benchmark version, and git commit metadata.

The engineering-law pass expands provenance with software version, nullable agent/prompt/model metadata, maximum steps, tool/browser mode, and timestamp fields. It also adds `replay-determinism` for repeated oracle-tool replay, `validate-artifacts` for typed run artifact validation, and generated `failure_gallery.md` artifacts for richer failure inspection.

## Current Results

The maintained validation summary is `docs/results.md`. Current recorded evidence includes:

- `uv run pytest`: 220 passed.
- `support_v0` validation: 50 tasks.
- `deep_10` validation: 10 hard long-horizon tasks.
- `ops_recovery_pilot` validation: 10 hard causal-recovery tasks.
- `oracle-tool` on `support_v0`: 50/50 passed.
- `null` on `support_v0`: 0/50 passed.
- `oracle-tool` on `deep_10`: 10/10 passed.
- `null` on `deep_10`: 0/10 passed.
- `oracle-tool` on `ops_recovery_pilot`: 10/10 passed.
- `null` on `ops_recovery_pilot`: 0/10 passed.
- Verifier mutation testing emits severity-aware rejection reports for `support_v0`, `deep_10`, and `ops_recovery_pilot`.
- v0.4 verifier gate: `support_v0`, `deep_10`, and `ops_recovery_pilot` all report 100% overall expected mutation rejection, 100% critical mutation rejection, and 0 critical false accepts in `runs/verifier_mutation_v04`.
- Next-phase suites: `ops_recovery_v1_50`, `infeasible_ops_v1_30`, and `approval_sla_v1_20` validate, oracle-tool passes them, null fails them, and all report 100% expected mutation rejection, 100% critical mutation rejection, and 0 critical false accepts in `runs/verifier_mutation_next`.
- Baseline matrix reporting now emits completed, skipped, and unsupported rows across null, oracle-state, oracle-tool, tool-only, browser-unguided, browser-process-guided, and hybrid-labeled baselines. The latest local next-phase matrix wrote `runs/baseline_matrix_next/baseline_matrix.json` with 11 completed rows, 9 skipped model/browser-backed rows, and 1 unsupported oracle-state row.
- Engineering-law checks include a claims ledger, verifier contracts, determinism replay, typed artifact validation, security/integrity docs, supply-chain notes, ADRs, and generated failure galleries.
- Reliability runner emits pass@k/pass^k reports; current smoke oracle-tool reliability run reports pass@1, pass@3, and pass^3 all at 1.0.
- Keyed `react-browser` on `support_v0`: 50 episodes completed in `runs/2026-05-29_18-09-39-346573`, 80% pass rate, 95.6% mean score.
- Keyed `react-browser` on `deep_10`: 10 episodes completed in `runs/2026-05-30_13-37-20-210122`, 100% pass rate, 100% mean score, 10.7 average browser actions, 5.4 average app surfaces visited, 100% required-app coverage, 100% browser-depth coverage, and 100% interruption metrics.

The earlier `deep_10` stress run `runs/2026-05-30_12-52-18-039561` is useful evidence too: it had high final-state score but failed process requirements. That failure motivated the current process-aware reporting and baseline behavior.

## Failure Analysis

The most useful failures are not generic "wrong answer" failures. They are operational mistakes:

- Missing a customer follow-up and completing an outdated remedy.
- Following archived policy instead of current policy.
- Trusting informal teammate advice over written policy.
- Issuing money before risk review.
- Mutating the right kind of object on the wrong customer or order.
- Producing a correct-looking final state without enough browser process evidence.

The three-demo package intentionally keeps one failure-analysis example. `followup_hard_012` demonstrates why dynamic events matter: a task can begin as one workflow and become another after the customer changes preference.

## Limitations

The current system is a compact simulated workplace, not a complete enterprise simulator. Important limitations:

- Storage is intentionally simple JSON-in-SQLite.
- Scenario families are still retail-support oriented.
- Verifiers are stronger after the v0.4 invariant layer, but still not exhaustive against every unsafe side effect.
- Browser-agent results depend on model, prompt, and local credentials.
- Current results are local validation evidence, not a public leaderboard.
- Verifier mutation rejection rates are hardening metrics, not proof of exhaustive verifier coverage. Raw mutation rejection is reported separately from expected rejection because some generated mutations are intentionally non-applicable to tasks without a refund, reply, or interruption in the oracle final state.

See `docs/limitations.md` for the maintained list.

## Next Research Steps

The next valuable work is not simply adding more tasks. The stronger path is to deepen the world:

- Add more scenario families with dedicated verifier logic.
- Add tasks where interruptions require post-event state repair, not only observation.
- Compare browser-only, tool-only, and process-guided baselines.
- Expand failure taxonomy around dynamic context and side-effect safety.
- Keep improving `docs/world_bible.md` so new tasks feel like they belong to one coherent organization.

For the current polish pass, follow `docs/research_preview_polish_plan.md`.
