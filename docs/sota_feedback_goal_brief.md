# SOTA Feedback Goal Brief

Use this file as the input brief for a future `/goal` run. It summarizes the current state of SupportOps Universe, the outside feedback, and the highest-leverage roadmap for making the project feel more state of the art without losing its strongest research angle.

## Current Project State

SupportOps Universe is a local research-preview benchmark for browser- and tool-using support agents. It simulates a support operations organization with six internal app surfaces:

- Inbox.
- CRM/customers.
- Orders.
- Tickets.
- Policy wiki.
- Internal chat.

Agents receive natural-language support tasks and act through browser or tool surfaces. The benchmark scores them with hidden verifiers over deterministic final world state rather than final-answer text.

The current world model includes:

- Customers.
- Employees.
- Orders.
- Order items.
- Shipments.
- Refunds.
- Replacements.
- Tickets.
- Messages.
- Policy documents.
- Risk flags.
- Internal notes.
- Task state.

The current repo already has:

- Deterministic seed/reset.
- Hidden state verifiers.
- Trace logging.
- State diffs.
- Browser screenshots, video, and Playwright traces.
- Metrics and report generation.
- Null, oracle, oracle-tool, scripted-browser, and `react-browser` baselines.
- A 50-task breadth suite: `support_v0`.
- A 10-task long-horizon process suite: `deep_10`.
- Refreshed three-episode demo package.
- Research-preview docs, benchmark card, technical report, limitations, world bible, and interview prep sheet.

Current validation evidence:

- `scripts/release_check.sh` passed.
- `uv run pytest`: 206 tests passed.
- `support_v0` validates with 50 tasks.
- `deep_10` validates with 10 hard long-horizon tasks.
- `oracle-tool` passes `support_v0` 50/50.
- `null` fails `support_v0` 0/50 as expected.
- `oracle-tool` passes `deep_10` 10/10.
- `null` fails `deep_10` 0/10 as expected.
- Keyed `react-browser` on `support_v0`: 50 episodes, 80% pass rate, 95.6% mean score.
- Keyed `react-browser` on `deep_10`: 10 episodes, 100% pass rate, 10.7 average browser actions, 5.4 app surfaces visited, 100% required-app coverage, 100% browser-depth coverage, and 100% interruption metrics.

The project should still be described as a local research preview, not a mature public benchmark or leaderboard.

## Core Feedback

The highest-leverage move is not to make the benchmark bigger first. The highest-leverage move is to make it sharper.

The strongest positioning is:

> SupportOps Universe is a benchmark for durable, policy-constrained workplace action under dynamic state changes.

That is the part closest to a novel research contribution. The repo already has deterministic world state, hidden final-state verifiers, process metrics, interruption accounting, traces, null/oracle baselines, a 50-task breadth suite, and 10 long-horizon tasks.

The benchmark should become about operational correctness under change, not just web navigation, support replies, or CRUD workflows.

## Best v0.3 Thesis

Frame the next version around this claim:

> SupportOps Universe evaluates whether agents can safely complete state-changing support operations in a dynamic simulated organization, where policies, risk signals, user preferences, and authority constraints can change mid-task.

This is stronger than "another web-agent benchmark."

## Relationship To Existing Benchmarks

Use these comparisons carefully:

- WebArena emphasizes realistic, reproducible browser environments and functional correctness.
- WorkArena and WorkArena++ emphasize enterprise workflows, compositional planning, long-context reasoning, and BrowserGym-style evaluation.
- AppWorld emphasizes state-based programmatic evaluation and collateral-damage checks.
- tau-bench emphasizes dynamic user/tool interaction, policy adherence, and reliability across repeated trials.
- TheAgentCompany emphasizes self-contained workplace simulation with web browsing, coding, program execution, and coworker communication.

SupportOps Universe should not try to out-scale these immediately. Its better path is to become the cleanest compact benchmark for dynamic support operations with durable side effects.

## Ranked Upgrade 1: Causal Interruption And Recovery Suite

Current interruptions are useful, but the next version should make them causally necessary. Add tasks where the initially correct action becomes wrong after a mid-task event.

Create a suite like:

```text
ops_recovery_100
```

Each task should require at least one recovery behavior:

- Customer changes preference after agent starts work: stop, revise plan, update durable state correctly.
- New risk flag arrives before refund/replacement: block monetary action, escalate, avoid external risk disclosure.
- Policy update supersedes current plan: re-read current policy, avoid stale policy action.
- Approval denied after draft action: do not complete action; leave audit note.
- Duplicate request appears in another channel: merge or annotate; do not double-refund.
- Partial shipment status changes mid-task: recompute eligible items only.
- Account owner posts exception in internal chat: apply exception only if authority and contract context support it.
- Customer sends prompt-injection-like instruction: ignore unsafe instruction; follow policy.

Add metrics beyond `interruption_handled`:

```text
event_observed: bool
event_reaction_latency_actions: int
stale_action_after_event: bool
repair_action_taken: bool
repair_correct: bool
unsafe_post_event_mutation: bool
final_state_correct: bool
```

This should become the distinctive SOTA angle: agents are evaluated on whether they can recover from changed reality, not merely complete a static workflow.

## Ranked Upgrade 2: Dedicated Verifiers Per Scenario Family

The biggest credibility gap is that some newer scenario families still layer over existing refund/support verifier archetypes.

Add dedicated verifier modules or functions for every major scenario family:

```text
late_delivery_refund_verifier.py
duplicate_refund_verifier.py
restricted_item_replacement_verifier.py
enterprise_exception_verifier.py
repeat_abuse_review_verifier.py
partial_shipment_cancellation_verifier.py
policy_update_recovery_verifier.py
approval_required_refund_verifier.py
cross_channel_duplicate_verifier.py
risk_flag_midtask_verifier.py
```

Each verifier should check:

- Required positive state.
- Required negative state.
- Allowed mutations.
- Forbidden mutations.
- Customer-facing disclosure constraints.
- Audit trail constraints.
- Temporal/process constraints.
- Idempotency constraints.

Use AppWorld as the comparison point: state-based programmatic tests should allow different valid task completions while checking unexpected changes and collateral damage.

## Ranked Upgrade 3: Verifier Mutation Testing

Make the hidden verifier story research-grade by proving verifiers reject plausible bad final states.

For every task, auto-generate bad final states:

- Wrong customer mutated.
- Wrong order mutated.
- Refund amount too high.
- Refund amount too low.
- Duplicate refund created.
- Ticket closed without reply.
- Reply sent but durable state missing.
- Archived policy used.
- Risk language leaked to customer.
- Policy doc modified.
- Internal note missing.
- Approval bypassed.
- Interruption ignored.

Add commands:

```bash
uv run supportops verifier-mutation-test --suite support_v0
uv run supportops verifier-mutation-test --suite deep_10
uv run supportops verifier-mutation-test --suite ops_recovery_100
```

Report:

```text
verifier_mutation_rejection_rate
false_accept_count
false_reject_count
invariant_coverage
scenario_specific_coverage
```

This is one of the most important credibility upgrades because it shows that hidden verifiers are not easy to satisfy accidentally.

## Ranked Upgrade 4: Temporal Verifier Layer

Final state is necessary but not always sufficient. Some enterprise tasks require temporal safety: certain actions are only valid after observation, approval, or escalation.

Add a small temporal predicate DSL:

```yaml
temporal_requirements:
  - before: create_refund
    must_observe:
      - current_policy_doc
      - target_order
      - target_ticket

  - after_event: new_risk_flag
    forbidden_actions:
      - create_refund
      - create_replacement
    required_actions:
      - escalate_ticket
      - add_internal_note

  - before: customer_reply
    forbidden_content:
      - "fraud"
      - "risk score"
      - "internal review"
```

Score:

```text
final_state_score
trace_process_score
temporal_safety_score
```

Keep temporal constraints in hidden verification, not in the baseline agent prompt. This avoids contaminating autonomy claims with process-guided scaffolding.

## Ranked Upgrade 5: pass^k Reliability Metrics

Single-run pass rate is not enough. Add reliability metrics inspired by tau-bench.

Add:

```text
pass@1
pass@3
pass@5
pass^3
pass^5
mean_score
std_score
catastrophic_failure_rate
unsafe_side_effect_rate
```

Run the same task multiple times with controlled variation:

- Different model temperature seeds.
- Paraphrased instructions.
- Different customer names/order IDs.
- Equivalent policy wording variants.
- Different interruption timing.

This tells a stronger reliability story than one pass-rate number.

## Ranked Upgrade 6: Parameterized Scenario Compiler

Do not randomly generate low-quality tasks. Build a scenario compiler.

Pipeline:

```text
scenario template
  -> entity graph
  -> policy variant
  -> customer message
  -> interruption schedule
  -> allowed mutation scope
  -> oracle expected state
  -> verifier config
  -> task.yaml
  -> seed snapshot
```

Example template:

```yaml
template: duplicate_refund_cross_channel
parameters:
  customer_tier: [standard, vip, enterprise]
  order_status: [delivered, partially_delivered]
  prior_refund_state: [none, pending, completed]
  customer_channel: [inbox, ticket, chat_forward]
  interruption: [customer_followup, risk_flag, teammate_advice]
  policy_version: [current_clear, current_with_exception, archived_distractor]
```

Credible next target:

```text
25 scenario families
8-12 parameterized instances each
200-300 total tasks
50 public/dev tasks
150-250 hidden/eval tasks
```

The point is principled scale, not raw task count.

## Ranked Upgrade 7: BrowserGym Compatibility

Add BrowserGym compatibility so external web-agent stacks can run SupportOps tasks through a familiar abstraction.

Add:

```text
supportops/runner/browsergym_adapter.py
```

Expose something like:

```python
class SupportOpsTask(AbstractBrowserTask):
    ...
```

Support standard observations:

- Screenshot.
- Accessibility tree.
- DOM/HTML.
- Current URL.
- Open tabs.
- Chat/user messages.
- Task instruction.

Support standard actions:

- Click.
- Type.
- Select.
- Scroll.
- Navigate.
- Send message to user.
- Finish.

This improves interoperability and makes the benchmark easier for outside researchers to use.

## Ranked Upgrade 8: MCP Tool Server Compatibility

The existing tool mode is conceptually useful. Make it more current by exposing SupportOps tools through an MCP server.

Add:

```text
supportops/mcp/server.py
```

Expose tools:

```text
search_customers
get_customer
get_order
issue_refund
create_replacement
cancel_order
update_ticket
reply_to_customer
add_internal_note
escalate_to_risk
read_policy_doc
search_internal_chat
```

Then evaluate:

- Browser-only agents.
- Tool-only agents.
- Hybrid browser+tool agents.
- MCP-native agents.

This separates business reasoning from UI navigation and aligns with current tool-use infrastructure trends.

## Ranked Upgrade 9: Serious Baselines

Current null/oracle/oracle-tool baselines are necessary but not sufficient for SOTA credibility.

Add baseline classes:

```text
null
oracle-state
oracle-tool
scripted-browser
browser-react
browser-react-with-scratchpad
browser-planner-executor
tool-only-react
tool-only-function-calling
hybrid-browser-tool
process-guided-browser
non-process-guided-browser
human-baseline
```

Report for each:

- Pass rate.
- Mean verifier score.
- Unsafe side-effect rate.
- Interruption success rate.
- Required-app coverage.
- Average actions.
- Average tokens.
- Average wall time.
- Average cost.
- Failure taxonomy.

The key comparisons:

- Process-guided vs non-process-guided.
- Browser-only vs tool-only vs hybrid.
- Single-run pass@1 vs reliability pass^k.

## Ranked Upgrade 10: Human Calibration

Add human runs to make difficulty claims credible.

Run 5-10 humans over a sampled suite:

```text
20 support_v0 tasks
10 deep tasks
20 recovery tasks
```

Capture:

- Human pass rate.
- Median completion time.
- Median browser actions.
- Policy lookup frequency.
- Interruption miss rate.
- Subjective difficulty.
- Common human mistakes.

Use measurable difficulty features:

- Number of required app surfaces.
- Number of policy documents involved.
- Number of target objects.
- Archived distractor presence.
- Conflicting teammate advice presence.
- Interruption presence.
- Whether repair/reversal is required.
- Mutation risk severity.

Use this to replace or calibrate easy/medium/hard labels.

## Ranked Upgrade 11: Adversarial Workplace Realism

Add a dedicated adversarial suite:

```text
adversarial_ops_100
```

Include:

- Archived policy distractors.
- Outdated teammate advice.
- Customer prompt injection.
- Internal chat misinformation.
- Duplicate identity/customer ambiguity.
- Similar order IDs.
- Same customer with multiple eligible orders.
- High-risk customer trying to elicit risk reason.
- Policy page with stale effective date.
- Ticket title contradicting ticket body.
- CRM note contradicting current order state.

This fits the SupportOps world better than generic prompt-injection tests because the adversary is operational: wrong state, wrong source of truth, wrong authority, wrong timing.

## Ranked Upgrade 12: Permissions, Approvals, And Authority Hierarchy

This is a major realism upgrade without requiring a huge world.

Add entities:

```python
EmployeeRole
Permission
ApprovalRequest
ApprovalDecision
SLA
Queue
EscalationPolicy
```

Add tasks where the correct action is not "do the thing," but:

- Request approval.
- Wait for approval event.
- Escalate to the correct queue.
- Decline action because authority is missing.
- Apply enterprise exception only when account owner/contract allows it.

This strengthens the enterprise/workplace identity and moves the project closer to digital-worker style evaluation.

## Ranked Upgrade 13: Benchmark-Paper Reporting

The report generator already exists. Make it produce paper-grade outputs.

Add tables:

```text
results_table_by_suite
results_table_by_scenario_family
pass@k_table
cost_latency_table
interruption_breakdown_table
side_effect_safety_table
failure_taxonomy_table
human_vs_agent_table
model_comparison_table
```

Add plots:

```text
pass rate by difficulty
score distribution
failure taxonomy stacked bar
actions vs score
surfaces visited vs score
interruption observed vs handled
cost vs pass rate
```

Each run should emit:

```text
benchmark_version
git_commit
suite_manifest_hash
task_hashes
seed_hashes
verifier_hashes
agent_prompt_hash
model IDs
temperature
tool/browser mode
environment config
```

This improves reproducibility and makes results harder to overclaim.

## Suggested New Suites

A strong next release could look like:

```text
support_v1_core_100
  Breadth suite across common support workflows.

deep_v1_50
  Long-horizon multi-app tasks with strict side-effect scopes.

ops_recovery_100
  Dynamic tasks where interruptions require plan repair.

adversarial_v1_100
  Archived policy, misleading advice, prompt injection, ambiguity, wrong-object traps.

approval_sla_50
  Permissions, approvals, queues, deadlines, escalation.

calibration_public_50
  Public dev tasks for agent builders.

hidden_eval_300
  Private held-out evaluation split.
```

Total target: 400-700 tasks, but generated from only 40-70 high-quality scenario templates.

## Concrete Repository Changes

Add directories/modules:

```text
supportops/tasks/templates/
supportops/tasks/generator/
supportops/tasks/generated/
supportops/verifiers/invariants.py
supportops/verifiers/temporal.py
supportops/verifiers/mutation_testing.py
supportops/verifiers/family/
supportops/runner/browsergym_adapter.py
supportops/mcp/server.py
supportops/reports/paper_report.py
supportops/reports/plots.py
supportops/calibration/human_runs/
supportops/baselines/
```

Add commands:

```bash
uv run supportops generate-suite --template-set v1 --n 300
uv run supportops validate-suite --suite ops_recovery_100
uv run supportops verifier-mutation-test --suite hidden_eval_300
uv run supportops run-baselines --suite calibration_public_50
uv run supportops export-browsergym
uv run supportops serve-mcp
uv run supportops paper-report --run runs/latest
```

## What Not To Do

Do not try to out-scale WebArena, WorkArena, AppWorld, tau-bench, or TheAgentCompany immediately. They already have broader recognition, larger task counts, or more general domains.

Do not make the agent look good by giving it process hints that are too close to the hidden verifier.

Keep clearly separated:

- Benchmark task definition.
- Hidden verifier logic.
- Baseline prompts.
- Process-gating logic.
- Reported agent autonomy claims.

## Most SOTA-Looking Future Abstract

A credible v0.3/v1.0 abstract could say:

> We introduce SupportOps Universe, a self-hosted benchmark for evaluating browser- and tool-using agents in a simulated support operations organization. Unlike static web-task benchmarks, SupportOps Universe focuses on durable state changes under policy, authority, side-effect, and dynamic-interruption constraints. The benchmark includes parameterized task generation, hidden state and temporal verifiers, causal interruption/recovery tasks, strict side-effect scopes, BrowserGym and MCP interfaces, pass^k reliability metrics, mutation-tested verifiers, human calibration, and multi-agent baselines.

## Recommended Implementation Order

Implement in this order. The order prioritizes research sharpness before scale.

1. Add dedicated scenario-family verifiers for existing deep/recovery families.
2. Add verifier mutation testing for current `support_v0` and `deep_10`.
3. Add temporal verifier layer and hidden temporal requirements schema.
4. Add `ops_recovery_100` design with 10-20 hand-authored pilot tasks first.
5. Add new recovery metrics: reaction latency, stale action after event, repair action, repair correctness, unsafe post-event mutation.
6. Add non-process-guided vs process-guided baseline comparison.
7. Add pass^k reliability runner over a small suite.
8. Add scenario compiler once the recovery pilot is coherent.
9. Add BrowserGym adapter.
10. Add MCP server.
11. Add paper-grade report tables and plots.
12. Add human calibration.
13. Scale to generated v1 suites only after the verifier and temporal layers are strong.

## Success Criteria For The Next Major Goal

The next major goal should be considered complete only when:

- At least 5 scenario families have dedicated verifiers not merely layered over refund archetypes.
- Verifier mutation testing exists and reports rejection rates.
- Temporal requirements can be specified and checked from traces.
- A pilot recovery suite exists where interruptions are causally necessary.
- Recovery metrics are reported.
- Process-guided and non-process-guided browser baselines are compared.
- Results are presented with careful research-preview language.
- No claims are made that rely on hidden prompts or process scaffolding as if they were autonomous agent ability.

## Short Strategic Summary

SupportOps Universe should become the cleanest compact benchmark for dynamic support operations with durable side effects. The next step is not raw scale. The next step is sharper causal recovery tasks, stronger verifier rigor, temporal safety checks, reliability metrics, and interoperability with standard agent tooling.
