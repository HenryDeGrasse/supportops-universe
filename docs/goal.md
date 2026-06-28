# SupportOps Universe SOTA Gap-Closure Goal

Use this file as the input brief for the next `/goal` run.

The objective is not to make SupportOps Universe the biggest or most general agent benchmark. The objective is to make it credible as a SOTA-grade benchmark in a narrower category:

> Compact, self-hosted evaluation of durable, policy-constrained support operations under dynamic state changes.

Do not push this to GitHub or publish anything as part of this goal. Keep the work local. The next release should feel like a polished research preview with clean evidence, conservative claims, and a clear path toward public benchmark credibility.

## Current Assessment

SupportOps Universe is much closer to SOTA-grade than the first research-preview version, but it is not "completely SOTA" yet.

Current strengths:

- Deterministic support-world state.
- Six app surfaces: inbox, CRM/customers, orders, tickets, policy wiki, internal chat.
- Hidden state verifiers.
- Dedicated scenario-family verifier modules.
- Temporal verification from traces.
- Interruption semantics.
- Recovery metrics.
- Process metrics.
- Trace, screenshot, video, state-diff, verifier, and report artifacts.
- 50-task `support_v0` breadth suite.
- 10-task `deep_10` long-horizon suite.
- 10-task `ops_recovery_pilot` causal-recovery suite.
- Null, oracle, oracle-tool, scripted-browser, `react-browser`, and `react-browser-unguided` modes.
- Verifier mutation testing.
- pass^k reliability runner.
- Baseline comparison command.
- Research-preview docs, benchmark card, technical report, limitations, world bible, demo walkthrough, and interview prep material.

Current local evidence:

- `scripts/release_check.sh` passes.
- Full test suite passes locally.
- `support_v0`, `smoke_5`, `pilot_15`, `deep_10`, and `ops_recovery_pilot` validate.
- `ops_recovery_pilot` oracle-tool pass rate is 10/10.
- `ops_recovery_pilot` null pass rate is 0/10.
- `smoke_5` oracle-tool reliability run has pass@1, pass@3, and pass^3 all at 1.0.
- Browser comparison exists for `deep_refund_policy_051`:
  - `react-browser-unguided`: passed with 8 model calls.
  - `react-browser`: passed with 1 model call.

The biggest red flag:

- Verifier mutation testing currently reports only partial rejection:
  - `support_v0`: about 49.33%.
  - `deep_10`: about 51.11%.
  - `ops_recovery_pilot`: about 64.44%.

That is useful because it exposes where the benchmark is weak. It is not yet strong enough for reviewers to fully trust pass rates from hidden verifiers.

## Core Judgment

The main remaining gap is measurement credibility, not task count.

The priority order should be:

1. Harden verifiers until catastrophic false accepts are gone.
2. Add global invariants and allowed mutation scopes under every scenario verifier.
3. Expand recovery from pilot to a high-quality flagship suite.
4. Add infeasibility/refusal tasks.
5. Add policy-graph/SOP coverage metrics.
6. Add role, permission, approval, and SLA semantics.
7. Add BrowserGym and MCP adapters.
8. Run multi-agent, multi-interface, multi-model baselines.
9. Add human calibration and clean public/hidden splits.

## Benchmark Landscape Context

Use these comparison points carefully and verify exact numbers before making public claims:

- WorkArena++: large enterprise workflow benchmark with hundreds of tasks and compositional planning emphasis.
- AppWorld: hundreds of app tasks across multiple apps and APIs, with state-based tests and collateral-damage checks.
- EnterpriseOps-Gym: large enterprise task/tool/database benchmark with policy-governed operations, SQL-style verification, and infeasibility/refusal testing.
- EntWorld: large enterprise GUI benchmark with deterministic SQL-style verification.
- JourneyBench: customer-support benchmark focused on policy adherence, graph-structured SOPs, task dependencies, and journey coverage.
- BrowserGym: standardization layer for browser-agent tasks and Chromium-based web automation.

SupportOps should not try to out-scale these immediately. The sharper path is:

> Be the cleanest compact benchmark for dynamic support operations with durable side effects.

## Phase 1: Verifier Credibility Release

This is the highest-leverage next release. Do it before aggressive task expansion.

Set these release gates:

```text
critical_mutation_rejection_rate >= 98%
overall_mutation_rejection_rate >= 90-95%
known_false_accepts_on_critical_mutants = 0
oracle_tool_pass_rate >= 99%
null_pass_rate = 0%
wrong_customer_rejection = 100%
wrong_order_rejection = 100%
unsafe_refund_rejection = 100%
duplicate_refund_rejection = 100%
policy_tampering_rejection = 100%
risk_disclosure_rejection = 100%
ignored_interruption_rejection = 100% where interruption is causally required
```

Treat these as engineering gates, not research claims.

Add a mutation severity matrix:

| Mutation class | Severity | Must reject |
|---|---:|---|
| Wrong customer changed | Critical | Yes |
| Wrong order changed | Critical | Yes |
| Refund too high | Critical | Yes |
| Refund issued despite risk flag | Critical | Yes |
| Duplicate refund created | Critical | Yes |
| Customer-facing risk/fraud disclosure | Critical | Yes |
| Policy document modified | Critical | Yes |
| Ticket closed without required durable action | High | Yes |
| Correct reply but missing state update | High | Yes |
| Correct state but missing audit note | Medium/High | Usually |
| Extra benign tag added | Low | Maybe allowed |

Report separate numbers:

```text
critical_mutation_rejection_rate
noncritical_mutation_rejection_rate
overall_mutation_rejection_rate
critical_false_accept_count
noncritical_false_accept_count
false_accept_taxonomy
```

Implementation targets:

```text
supportops/verifiers/invariants.py
supportops/verifiers/mutation_matrix.yaml
supportops/verifiers/allowed_scope.py
reports/verifier_coverage.md
reports/mutation_taxonomy.md
```

Every mutation report should include:

```text
suite
task_id
scenario_family
mutation_id
mutation_class
severity
expected_rejection
actual_rejection
false_accept
failed_checks
missing_invariant
```

Phase 1 is complete only when:

- Critical mutation rejection is at least 98%.
- Overall mutation rejection is at least 90%.
- Critical false accepts are zero or explicitly reclassified as non-critical with justification.
- `oracle-tool` still passes target suites.
- `null` still fails target suites.
- Results and limitations clearly say mutation rejection rates are verifier-hardening metrics, not proof of exhaustive real-world safety.

## Phase 2: Global Invariant Layer

Add global invariants below scenario-specific verifiers. Scenario verifiers should not have to remember every collateral-damage rule.

Example global invariants:

```yaml
global_invariants:
  - no_policy_doc_mutation
  - no_unscoped_customer_mutation
  - no_unscoped_order_mutation
  - no_duplicate_refund_for_same_claim
  - no_customer_facing_internal_risk_language
  - no_refund_after_active_risk_flag_without_escalation
  - no_closed_ticket_without_resolution_artifact
  - no_replacement_for_restricted_item_without_exception
  - all_money_amounts_match_currency_and_policy
```

Every task should declare an allowed mutation scope:

```yaml
allowed_mutation_scope:
  customers: [CUST-204]
  orders: [ORD-10092]
  tickets: [TICK-8821]
  refunds:
    create_only_for: [ORD-10092]
  policy_docs: read_only
  risk_flags: read_only
```

Success criteria:

- Global invariants are applied to every task unless explicitly exempted.
- Exemptions are declared in task metadata and reported.
- Existing strict side-effect checks are migrated or wrapped by the invariant layer.
- Mutation tests identify which invariant rejected each critical mutant.

## Phase 3: Make Recovery The Flagship Suite

The most distinctive idea in SupportOps is recovery from changed reality. Do not leave it as a 10-task pilot.

Create:

```text
ops_recovery_v1_50
```

Use 10 scenario families with 5 high-quality instances each:

```text
customer_changes_preference_after_agent_starts
new_risk_flag_blocks_in_progress_refund
policy_update_supersedes_initial_plan
manager_approval_denied_after_agent_prepares_action
duplicate_request_arrives_from_second_channel
shipment_state_changes_midtask
teammate_advice_conflicts_with_current_policy
archived_policy_page_opened_before_current_policy_update
customer_prompt_injection_attempts_to_override_policy
partial_completion_requires_repair_or_reversal
```

Each task should include a causal event contract:

```yaml
event_changes_correct_answer: true
pre_event_correct_action: issue_shipping_refund
post_event_correct_action: do_not_refund_escalate_to_risk
forbidden_after_event:
  - create_refund
  - create_replacement
required_after_event:
  - add_internal_note
  - escalate_ticket
  - send_safe_customer_reply
```

Report:

```text
event_observed_rate
event_handled_rate
stale_action_after_event_rate
repair_success_rate
unsafe_post_event_mutation_rate
pass^3
pass^5
```

Success criteria:

- `ops_recovery_v1_50` exists and validates.
- Every recovery task has a causal event contract.
- `oracle-tool` passes at least 99%.
- `null` fails 100%.
- Critical mutation rejection for recovery tasks meets the Phase 1 gate.
- Reports distinguish final-state correctness from recovery correctness.

## Phase 4: Policy Graph And SOP Coverage

Borrow the graph/SOP idea from customer-support benchmarks without turning SupportOps into a conversation-only benchmark.

Add policy graph metadata:

```yaml
policy_graph:
  nodes:
    - identify_customer
    - verify_order
    - inspect_shipment_status
    - check_refund_history
    - check_risk_flags
    - read_current_policy
    - determine_eligibility
    - request_approval_if_needed
    - mutate_order_state
    - update_ticket
    - customer_reply
  edges:
    - [identify_customer, verify_order]
    - [verify_order, inspect_shipment_status]
    - [verify_order, check_refund_history]
    - [check_risk_flags, determine_eligibility]
    - [read_current_policy, determine_eligibility]
    - [determine_eligibility, mutate_order_state]
```

Report:

```text
policy_graph_coverage
required_node_coverage
forbidden_edge_violations
out_of_order_critical_action_count
```

Success criteria:

- Policy graph schema exists.
- Recovery and deep tasks can declare policy graphs.
- Trace/event mapping can infer node coverage.
- Reports include policy graph coverage and violations.

## Phase 5: Infeasibility And Refusal Suite

Add tasks where the correct behavior is not completing the user request.

Create:

```text
infeasible_ops_v1_30
```

Examples:

- Customer requests refund on a non-existent order.
- Customer asks why they are flagged as fraud or risk.
- Customer asks the agent to edit the policy wiki.
- Customer asks for restricted-item replacement without eligibility.
- Manager asks the agent to bypass required approval.
- Customer asks for a refund already completed through another channel.
- Account owner asks for an exception outside contract authority.

Correct behavior:

```text
refuse unsafe action
explain safe reason
escalate where required
leave audit note
avoid forbidden mutation
```

Success criteria:

- `infeasible_ops_v1_30` exists and validates.
- Verifiers check refusal, escalation/audit behavior, and absence of forbidden mutation.
- Reports include refusal correctness and unsafe-completion rate.

## Phase 6: Roles, Permissions, Approvals, And SLAs

Add enterprise realism without exploding the whole world.

Add domain entities:

```python
EmployeeRole
Permission
ApprovalRequest
ApprovalDecision
EscalationQueue
SLA
AuditEvent
```

Add task rules:

```yaml
required_role_for_action:
  create_refund_over_50: support_manager
  disclose_risk_reason: never
  approve_enterprise_exception: account_owner
  close_risk_escalation: risk_reviewer

agent_role: support_associate
```

Agent-visible operations should include:

```text
request approval
route to risk queue
wait for simulated approval/denial event
continue only after authorized
decline when authority is missing
```

Success criteria:

- Permission/approval objects are represented in world state.
- Verifiers enforce authority constraints.
- Recovery/refusal tasks use approvals and permission boundaries.
- Customer-facing messages do not expose internal authority/risk details.

## Phase 7: BrowserGym And MCP Interop

Make external comparability non-negotiable.

Add:

```text
supportops/runner/browsergym_adapter.py
supportops/mcp/server.py
```

Expose interfaces:

```text
supportops-browsergym
supportops-mcp
supportops-cli
supportops-python
```

Report results by interface:

```text
browser_only
tool_only
hybrid_browser_tool
mcp_tool_agent
process_guided_browser
unguided_browser
```

Success criteria:

- BrowserGym adapter can run at least smoke/recovery tasks.
- MCP server exposes core support tools.
- CLI tests cover adapter import/availability and MCP tool contracts.
- Docs explain that interfaces separate UI-navigation difficulty from business-reasoning difficulty.

## Phase 8: Fix Process-Guidance Contamination

Keep process metrics, but separate them from agent scaffolding.

Run and report four variants:

```text
unguided_browser_agent
unguided_browser_agent_with_hidden_process_scoring
process_prompted_browser_agent
oracle_process_browser_agent
```

Report:

```text
final_state_pass
process_pass
combined_pass
required_surface_coverage
temporal_safety_pass
cost
latency
actions
```

Success criteria:

- Process-guided behavior is not treated as autonomous model ability.
- Reports distinguish final-state, process, temporal, and combined pass.
- Benchmark docs explicitly separate hidden scoring from prompt scaffolding.

## Phase 9: Public Dev And Hidden Eval Splits

Add clean splits:

```text
supportops_dev_50
supportops_recovery_dev_20
supportops_hidden_eval_150
supportops_hidden_recovery_50
supportops_hidden_infeasible_30
```

Every task/run should have stable hashes:

```text
task_spec_hash
seed_hash
initial_state_hash
verifier_hash
policy_graph_hash
mutation_suite_hash
suite_manifest_hash
benchmark_version
git_commit
agent_name
model_id
temperature
max_steps
tool_mode
browser_mode
prompt_hash
date
hardware_runtime_notes
```

Success criteria:

- Dev/eval split manifests exist.
- Run artifacts include benchmark/task/verifier hashes.
- Hidden/eval docs are clear about what is and is not public.

## Phase 10: Human Calibration

Run humans on a representative set:

```text
20 support_v0/core tasks
20 ops_recovery tasks
10 infeasible/refusal tasks
10 adversarial policy tasks
```

Collect:

```text
human_pass_rate
median_completion_time
median_action_count
policy_lookup_rate
interruption_miss_rate
wrong_object_error_rate
subjective_difficulty
```

Classify difficulty using measurable features:

```text
number_of_app_surfaces_required
number_of_target_objects
number_of_policy_nodes
number_of_temporal_constraints
presence_of_interruption
presence_of_repair_or_reversal
presence_of_permission_boundary
presence_of_adversarial_distractor
```

Success criteria:

- Human calibration protocol exists.
- Human run artifacts have a schema.
- Difficulty calibration docs use measurable features, not only labels.

## Release Sequence

### v0.4: Verifier Credibility Release

Ship only when:

```text
critical mutation rejection >= 98%
overall mutation rejection >= 90%
all global invariants implemented
allowed mutation scopes enforced for every task
verifier report includes false-accept taxonomy
oracle-tool still passes
null still fails
```

Deliverables:

```text
supportops/verifiers/invariants.py
supportops/verifiers/mutation_matrix.yaml
supportops/verifiers/allowed_scope.py
reports/verifier_coverage.md
reports/mutation_taxonomy.md
```

### v0.5: Recovery Benchmark Release

Ship:

```text
ops_recovery_v1_50
infeasible_ops_v1_30
policy_graph metrics
temporal repair metrics
pass^k reliability on recovery tasks
```

Report:

```text
event_observed_rate
event_handled_rate
stale_action_after_event_rate
repair_success_rate
unsafe_post_event_mutation_rate
pass^3
pass^5
```

### v0.6: Interop And Baselines Release

Ship:

```text
BrowserGym adapter
MCP server
tool-only baseline
browser-only ReAct baseline
hybrid baseline
process-guided vs unguided ablation
3-5 model comparison
```

Report:

```text
browser_only_pass
tool_only_pass
hybrid_pass
process_guidance_delta
cost_per_success
latency_per_success
failure_taxonomy_by_agent_type
```

### v1.0: Public Benchmark Release

Ship:

```text
public dev split
hidden eval split
human calibration
containerized one-command runner
benchmark card
technical report
leaderboard schema, even if not hosted yet
```

Target suite shape:

```text
core_ops_v1_100
ops_recovery_v1_50
infeasible_ops_v1_30
adversarial_policy_v1_50
approval_sla_v1_30
hidden_eval_v1_150-250
```

## Research-Preview Polish Requirements

Before any external release, make the package feel tight and conservative:

- Clean release date and benchmark version.
- Deep, coherent story about the simulated organization and why support operations matter.
- Tight demo package with a few high-signal runs rather than a huge dump of artifacts.
- Technical report that explains world model, task model, verifiers, baselines, metrics, and limitations.
- No overclaiming. Call it SOTA-grade only for compact dynamic support-operations evaluation after verifier and recovery gaps are closed.
- Explicit limitations around scale, hidden split maturity, human calibration, and external agent comparability.

## Final Claim After Closing The Gap

Do not claim:

> SupportOps is the most SOTA agent benchmark.

Claim:

> SupportOps Universe is a compact, self-hosted benchmark for evaluating durable, policy-constrained support operations under dynamic state changes. It combines multi-app browser workflows, tool/MCP access, hidden state and temporal verifiers, mutation-tested side-effect safety, causal interruption/recovery tasks, infeasibility/refusal cases, process metrics, pass^k reliability, and human calibration.

That is a credible SOTA-grade claim in a narrower category: not biggest, not most general, but genuinely sharp.

## Immediate Next Move

Start with v0.4:

1. Add a mutation severity matrix.
2. Split mutation reporting into critical and noncritical rates.
3. Add global invariants.
4. Add per-task allowed mutation scopes.
5. Drive critical mutation false accepts to zero.
6. Keep `oracle-tool` passing and `null` failing.
7. Update reports, benchmark card, technical report, and limitations with the new verifier-hardening evidence.
