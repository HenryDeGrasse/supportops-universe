# Limitations

SupportOps Universe is a research-preview environment. These limitations should be kept visible because they make the project easier to evaluate honestly.

## Scope

- The world is a compact support-operations simulation, not a complete company simulator.
- Most tasks are still commerce-support workflows: refunds, replacements, cancellations, shipping exceptions, VIP credits, enterprise exceptions, and fraud/manual-review escalation.
- The project is designed for local evaluation and portfolio review, not for production support automation.

## Data Model

- The current persistence layer uses JSON world snapshots in SQLite rather than fully normalized relational tables.
- This is a deliberate v0.1 tradeoff for deterministic reset, easy state export, and simple state diffing.
- A mature shared benchmark would eventually need stronger migration discipline, richer relational constraints, and more realistic concurrent state.

## Task And Scenario Coverage

- `support_v0` has 50 tasks, but it still reuses a small set of core scenario archetypes.
- `deep_10` adds richer long-horizon process requirements and more scenario-family names. Dedicated family verifiers now exist for the recovery-oriented scenario families, but the world is still compact and support-domain specific.
- `ops_recovery_v1_50`, `infeasible_ops_v1_30`, and `approval_sla_v1_20` expand coverage, but they are still generated from a compact support-world model rather than independent expert-authored enterprise cases.
- The world does not yet cover broad workplace domains such as HR, procurement, finance operations, incident response, legal review, or sales operations.

## Verifier Coverage

- Verifiers check durable business outcomes and many side-effect constraints, but they are not exhaustive against every possible unsafe mutation.
- Strict side-effect scopes and allowed mutation scopes now apply across all task specs, with global invariants below scenario verifiers.
- A verifier pass means the final world state met the task's encoded expectations; it does not prove the agent acted safely in every broader real-world sense.
- Verifier mutation testing now reports raw rejection rate, overall expected rejection rate, critical rejection rate, noncritical rejection rate, and false accepts. The current v0.4 local gate has 0 critical false accepts on `support_v0`, `deep_10`, and `ops_recovery_pilot`, but this is still evidence about the current mutation matrix rather than proof that verifier coverage is complete.

## Browser-Agent Evidence

- Browser-agent results depend on local model credentials, model choice, prompt behavior, and runtime conditions.
- Recorded keyed runs are useful local validation evidence, not stable public leaderboard results.
- The current `react-browser` baseline includes process-guided behavior for deep tasks. That makes process requirements measurable, but it should not be overclaimed as a fully general autonomous browser-agent solution.

## Interruption Model

- The scheduler supports `at_step`, `after_action`, `after_state_change`, `elapsed_seconds`, and `before_finish` triggers.
- `elapsed_seconds` uses deterministic simulated episode time rather than real wall-clock delay.
- Current interruption metrics distinguish expected, fired, visible, observed, and handled events, but future work should add more tasks where handling requires meaningful repair after an already-started workflow.
- `ops_recovery_pilot` introduces causal recovery tasks and temporal requirements, but it is still a 10-task pilot. It should be scaled only after verifier mutation testing and temporal checks are stronger.
- `ops_recovery_v1_50` is now available as the expanded recovery suite. The remaining gap is not task count alone; future work should make the recovery events more diverse and add stronger temporal/process mutation operators.

## Interop And Calibration

- BrowserGym and MCP support currently exist as lightweight local adapters and contract surfaces, not as a mature externally certified integration.
- Baseline matrix reporting records skipped model/browser-backed rows when credentials or runtime budget are not available, and records unsupported rows for baselines whose implementation does not cover a suite.
- Public/dev and hidden/eval split manifests exist, and `supportops_hidden_eval_150` is populated with 150 local tasks. It is still a local split, not a hosted private evaluation service.
- Human calibration has a protocol and schema, but no real human results have been collected. Do not report human pass rates until actual runs exist.
- Determinism replay currently targets oracle/tool-style deterministic replay. Browser/model-backed runs remain dependent on model behavior, local credentials, and runtime conditions.
- Security and supply-chain docs reference NIST SSDF, SLSA, and OpenSSF as vocabulary and target posture only. The repository does not claim certification, a hosted security review, or mature public release provenance.

## External Validity

- The support policies, customers, orders, and employees are fictional.
- Results should not be generalized to real support operations without additional validation.
- The benchmark is best understood as an environment-design and agent-evaluation artifact: it tests whether agents can act coherently in a stateful simulated workplace.

## Recommended Language

Use:

- "research preview"
- "local benchmark environment"
- "simulated support organization"
- "hidden state verifiers"
- "illustrative local baseline results"

Avoid:

- "production-ready"
- "industry-standard benchmark"
- "definitive leaderboard"
- "complete company simulator"
- "solves support automation"
