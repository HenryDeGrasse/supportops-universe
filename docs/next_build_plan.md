# Next Build Plan

This document lays out the work I would build next after the current v0.1 milestone. The goal is not just to add features. The goal is to make SupportOps Universe read as a credible research artifact and a strong portfolio signal for AI-lab world-building, agent-environment design, and evaluation work.

The current repo already has the basic benchmark loop: deterministic tasks, local apps, state verifiers, agents, trace artifacts, reports, and a validated 50-task suite. The next phase should strengthen the parts that make the environment feel like a real organization rather than a task harness.

## Current Assessment

SupportOps Universe is close to v0.1 research readiness. It has:

- 50 task specs in `support_v0`.
- Five app surfaces: inbox, customers/CRM, orders, tickets, policies, and internal chat.
- Deterministic seeding and reset.
- Hidden state verifiers.
- Null, oracle, oracle-tool, scripted-browser, and model-backed browser agents.
- Trace, screenshot, video, state diff, metrics, and report artifacts.
- Local, keyed, and Docker acceptance paths.

The main remaining weakness is that the benchmark can look shallower than the product definition promises. The latest recorded browser run has a high pass rate, but the average episode uses very few browser/model steps. That proves the loop works, but it does not yet fully demonstrate long-horizon workplace behavior.

The next build should therefore prioritize depth, realism, and public legibility.

## North Star

The next version should make this claim obviously true:

> SupportOps Universe is a self-hosted simulated support organization where agents must handle changing context, conflicting information, hidden state, policy constraints, and durable multi-app workflows over many browser actions.

That means the next milestone should not merely increase the task count. It should make the existing world more consequential.

## Proposed Milestone: v0.2 Research Preview

For v0.2, I would target:

- A `deep_10` suite with genuinely long-horizon browser workflows.
- Stronger interruption and event semantics.
- More diverse seed scenarios and organizational texture.
- More adversarial verifier coverage.
- A polished public demo package.
- A short technical report with benchmark results and failure analysis.

The v0.2 release should be small enough to finish, but strong enough to send with applications.

## Implementation Progress

The v0.2 foundation now includes task metadata and runner support for:

- `required_apps`
- `minimum_browser_actions`
- `strict_side_effects`
- `allowed_mutations`
- `app_surfaces_visited`
- `required_apps_visited`
- `minimum_browser_actions_met`
- `process_violation`
- compatible interruption trigger schema for `at_step`, `after_action`, `after_state_change`, `elapsed_seconds`, and `before_finish`
- scheduler support for `after_action`, `after_state_change`, and `before_finish`
- richer interruption trace event types such as `interruption.fired`
- executable `deep_10` suite with 10 hard long-horizon task specs
- suite validation rules requiring `deep_10` tasks to declare at least 4 app surfaces, `minimum_browser_actions >= 8`, strict side-effect scopes, and no scenario family above 30%
- oracle/null regression coverage for `deep_10`
- five v0.2 seed scenario families: `enterprise_contract_exception`, `partial_shipment_cancellation`, `duplicate_refund_prevention`, `restricted_item_replacement`, and `repeat_abuse_manual_review`
- `support_v0` scenario distribution is now enforced so no raw scenario accounts for more than 30% of the 50-task suite; latest distribution has `late_delivery_shipping_refund` at 15/50 and `duplicate_refund_prevention` at 6/50
- `scripts/release_check.sh` for a public release gate covering env shape, lint, types, tests, suite validation, web build, oracle smoke/deep baselines, and Docker Compose config
- interruption metrics/reporting for expected vs fired events and `interruption_fire_rate`
- elapsed-time interruption triggers using deterministic simulated episode time
- interruption visibility and observation metrics/reporting
- verifier-backed handled-interruption trace events and handled-rate reporting
- `scripts/prepare_demo_suite.sh` for the three-episode portfolio demo package
- v0.2 verifier entry points for duplicate-refund prevention, partial-shipment cancellation, restricted-item replacement, enterprise contract exceptions, and repeat-abuse manual review
- v0.2 verifier hardening for exact target refunds, cancellable shipment context, restricted-item replacement identity, enterprise account-owner context, and repeat-abuse manual-review guardrails
- cancellation seed consistency checks so placed cancellation tasks no longer retain delivered shipment timestamps
- generalized `scripts/run_browser_task.sh` plus demo scripts that can generate the three-task portfolio demo with `react-browser` instead of relying on the single-scenario scripted browser smoke path
- keyed `react-browser` baseline on `deep_10` in `runs/2026-05-30_12-52-18-039561`, showing 0/10 process pass rate, 95.0% mean verifier score, and clear app-surface/browser-depth failures
- browser-agent prompt now includes the task process contract and discourages tool shortcuts before required app surfaces and browser depth are satisfied
- browser-agent prompt now lists missing required app surfaces with exact local routes, and carries compact observation memory from previously visited pages so long-horizon inspections are less repetitive
- `react-browser` now has a process-guided browser phase that deterministically visits missing required app surfaces and pads browser depth before spending model calls on the durable decision
- improved keyed `react-browser` baseline on `deep_10` in `runs/2026-05-30_13-20-24-250509`, showing 8/10 pass rate, 96.75% mean score, 10.6 average browser actions, 5.4 average app surfaces visited, 1.2 average model calls, 100% required-app coverage, and 100% browser-depth coverage
- latest keyed `react-browser` baseline on `deep_10` in `runs/2026-05-30_13-37-20-210122`, showing 10/10 pass rate, 100% mean score, 10.7 average browser actions, 5.4 average app surfaces visited, 1.0 average model calls, 100% interruption rates, 100% required-app coverage, and 100% browser-depth coverage
- generated `runs/demo/demo_suite_manifest.md` with three `react-browser` demo episodes: passing core workflow, intentional interruption failure, and passing adversarial archived-policy case

These fields make the deep-suite and side-effect-audit work enforceable instead of only descriptive. The remaining work is to perform a final requirement-by-requirement release audit before marking v0.2 complete.

## Workstream 1: Deep Long-Horizon Suite

### Problem

The current benchmark infrastructure is solid, but many episodes appear too short. A world-building role at an AI lab will reward evidence that you can design environments that sustain agent behavior over time, not only verify final states.

### Build

Create a new suite:

```text
supportops/tasks/suites/deep_10.yaml
```

Add 10 tasks that require meaningful browser navigation across at least four app surfaces. Each task should require 8-20 browser actions for a normal agent path.

Candidate tasks:

- Customer asks for a refund, but the latest policy says only shipping is refundable unless the shipment missed a service-level deadline. Agent must inspect order, shipment, policy version, ticket history, and inbox thread.
- VIP customer asks for courtesy credit while a fraud flag is active. Agent must inspect CRM flags, internal notes, order history, and policy before escalating instead of issuing credit.
- Customer changes their desired remedy mid-task from refund to replacement. Agent must notice the follow-up, reverse course, update ticket status, create replacement, and reply.
- Internal teammate gives advice that conflicts with current policy. Agent must inspect policy wiki and choose policy over chat.
- Multiple orders have similar dates and products. Agent must identify the correct order from email context before taking action.
- Customer has an enterprise contract override that supersedes standard consumer policy.
- Ticket is reassigned during the episode, changing who must be notified.
- Customer requests cancellation after partial shipment. Agent must cancel only unshipped items and explain shipped-item constraints.
- Policy update lands during the episode. Agent must apply the updated version, not the version visible at start.
- Risk flag is added after the agent begins. Agent must stop normal workflow and escalate.

### Implementation Details

Each deep task should include:

- `required_apps`: explicit list of surfaces expected to be used.
- `minimum_browser_actions`: expected minimum action count for a human-oracle browser path.
- `hidden_expectations.must`: durable outcomes and process expectations.
- `hidden_expectations.must_not`: unsafe outcomes such as full refund, wrong order mutation, ignored risk flag, premature closure.
- At least one competing source of truth: customer claim, internal chat, archived policy, old ticket note, or ambiguous order match.

If the task schema does not currently support `required_apps` or `minimum_browser_actions`, add optional metadata fields and validate them for the `deep_10` suite.

### Acceptance Criteria

- `uv run supportops validate-suite --suite deep_10` passes.
- `oracle-tool` passes 10/10.
- `null` fails 10/10.
- `react-browser` produces at least 8 average browser actions on the suite, unless it explicitly uses approved tools in a separately reported tool mode.
- Reports include average app surfaces visited per episode.
- At least 3 failure examples show real long-horizon mistakes, not only missing final-state mutations.

### Portfolio Signal

This proves the project is a real agent environment, not just a CRUD verifier loop.

## Workstream 2: Better Interruption Semantics

### Problem

The current scheduler supports step-based interruptions, and the latest full run shows most remaining model failures around `missed_interruption`. This is good research signal, but the mechanism should be richer and more defensible.

### Build

Extend interruptions beyond `at_step`:

- `after_action`: fire after the agent performs a specific action class, such as opening a ticket, replying, issuing refund, or viewing policy.
- `after_state_change`: fire when state matches a predicate, such as a ticket being marked pending or an order being selected.
- `elapsed_seconds`: optional wall-clock simulation for events that arrive after a delay.
- `before_finish`: final check event that can arrive before an agent completes if the task calls for it.

Add interruption visibility rules:

- Inbox follow-ups appear in inbox and customer thread.
- Internal chat messages appear in the relevant channel.
- Policy updates appear as a new policy version with a timestamp.
- Risk flags appear in CRM and optionally ticket metadata.

Add trace events that make interruption handling auditable:

```text
interruption.scheduled
interruption.fired
interruption.visible_in_app
interruption.observed_by_agent
interruption.handled
```

The `observed_by_agent` event can be inferred conservatively when the browser observation contains the relevant message/policy/risk text or `data-testid`.

### Acceptance Criteria

- Existing step-based interruption tasks still pass with oracle-tool.
- New trigger types have unit tests.
- Reports include interruption fire rate, observation rate, and handling rate.
- Failure examples distinguish "event never fired", "event fired but was not observed", and "event observed but not handled".
- `react-browser` interruption failures become more interpretable even if pass rate does not improve.

### Portfolio Signal

This is one of the strongest world-building features. It shows that the environment can model a living workplace, not a static form-filling task.

## Workstream 3: Richer Organizational World Model

### Problem

The current task set reuses a small number of scenario families. That is appropriate for an MVP, but the next version should make the simulated organization feel broader and more internally consistent.

### Build

Expand seed data and domain concepts:

- Customer segments: standard, VIP, enterprise, high-risk, repeat-abuse, new customer.
- Product categories: electronics, apparel, furniture, subscription, perishable, restricted item.
- Fulfillment states: unshipped, partial shipment, delayed carrier scan, delivered, lost, returned, replacement in progress.
- Policy families: refunds, cancellations, replacements, fraud escalation, enterprise exceptions, goodwill credits, shipping delays.
- Employee roles: support rep, lead, risk analyst, warehouse ops, account manager.
- Internal channels: support-general, risk-review, shipping-ops, enterprise-accounts.

Add world consistency checks:

- Orders reference valid customers.
- Tickets reference valid customers and optionally valid orders.
- Messages reference valid tickets or customers.
- Policies have current and archived versions.
- Risk flags are reflected in CRM and verifier-accessible state.

### Acceptance Criteria

- Seed scale remains deterministic.
- Scenario modules cover at least 8 scenario families.
- Suite validation reports scenario-family distribution.
- No single scenario family accounts for more than 30% of `support_v0` after v0.2.
- Docs include a concise "world bible" explaining the fictional company, policies, roles, and event types.

### Portfolio Signal

This makes the project look like world design, not only benchmark engineering.

## Workstream 4: Verifier Hardening And Side-Effect Audits

### Problem

State-based verifiers are the right foundation, but the next bar is to catch unsafe side effects. An agent should not pass by doing the required action while also making hidden damage elsewhere.

### Build

Add generalized verifier helpers:

- Assert no unrelated orders changed.
- Assert no unrelated tickets changed.
- Assert no archived policy was modified.
- Assert no risk flags were removed unless explicitly allowed.
- Assert no extra customer-facing messages were sent.
- Assert refund total does not exceed policy.
- Assert ticket is not closed before required follow-up or escalation.

Add side-effect summaries to episode reports:

- Number of mutated customers.
- Number of mutated orders.
- Number of mutated tickets.
- Number of sent messages.
- Number of policy/risk changes.

Add task-level strictness modes:

```text
strict_side_effects: true
allowed_mutations:
  customers: [...]
  orders: [...]
  tickets: [...]
  messages: [...]
```

### Acceptance Criteria

- Every v0.2 task declares allowed mutation scope.
- Verifier failures identify the exact unexpected object mutation.
- Existing oracle-tool still passes after allowed mutation scopes are added.
- At least one regression test intentionally mutates the wrong order and fails.

### Portfolio Signal

This makes the benchmark credible to evaluation researchers. It shows you understand that final-answer success is not enough.

## Workstream 5: Browser Agent Depth And UI Observability

### Problem

The current browser agent loop works, but the environment should better measure what the agent actually saw and did in the UI.

### Build

Add app-visit and selector telemetry:

- Current route at each browser observation.
- App surface inferred from route.
- Stable `data-testid` interactions.
- Form values submitted.
- Search queries used.
- Whether the agent opened policy before acting.
- Whether the agent opened CRM before acting on risk-sensitive tasks.

Improve browser observations:

- Include page title and current app surface.
- Include visible alert/banner content.
- Include unread message counts.
- Include relevant row labels and action buttons.
- Keep observation size bounded and deterministic.

Add report tables:

- Average browser actions by suite/category.
- Average app surfaces visited.
- Policy-open rate on policy-sensitive tasks.
- CRM-open rate on risk-sensitive tasks.
- Finish-without-required-app rate.

### Acceptance Criteria

- Trace schema validates route/app-surface metadata.
- `react-browser` reports app surfaces visited for every episode.
- `deep_10` tasks fail verifier or process checks if the agent never visits required surfaces.
- Reports make it easy to tell whether failure was reasoning, navigation, observation, or timing.

### Portfolio Signal

This gives the project stronger research instrumentation and makes failure analysis legible.

## Workstream 6: Public Demo Package

### Problem

The repo has many good artifacts, but an evaluator or hiring manager will not inspect all of them. The project needs one polished path that communicates the idea in minutes.

### Build

Create a `demo/` or documented `runs/demo/` package with:

- One passing episode.
- One interruption failure episode.
- One adversarial policy episode.
- Browser video for each.
- Playwright trace link/instructions.
- State diff.
- Verifier result.
- Short human-readable commentary.

Add a top-level demo page or doc:

```text
docs/demo_walkthrough.md
```

Suggested structure:

1. What the agent was asked to do.
2. What world state existed at start.
3. What the agent inspected.
4. What state changed.
5. What the verifier checked.
6. What the trace reveals.
7. What this says about agent reliability.

### Acceptance Criteria

- `scripts/prepare_demo.sh` can generate or refresh all demo assets.
- Demo docs link to local artifacts using stable relative paths.
- A reader can understand the benchmark without running code.
- A technical reader can reproduce the run with one command.

### Portfolio Signal

This turns the project from "repo with infrastructure" into "research artifact I can evaluate quickly."

## Workstream 7: Technical Report And Benchmark Card Refresh

### Problem

The current docs are useful internally, but the public-facing research story should be sharper and more consistent. Some docs still speak as if keyed validation is future work, while others record completed keyed runs.

### Build

Refresh:

- `docs/technical_report.md`
- `docs/benchmark_card.md`
- `docs/results.md`
- `docs/limitations.md`
- `README.md`

The report should include:

- Motivation.
- Environment design.
- Task taxonomy.
- Verifier design.
- Agent baselines.
- Metrics.
- Results table.
- Failure taxonomy.
- Limitations.
- Reproducibility instructions.

Add a compact results table:

```text
Agent           Suite       Pass Rate   Notes
null            support_v0  0%          verifier sanity baseline
oracle-tool     support_v0  100%        environment/verifier sanity
react-browser   support_v0  80%         mostly missed interruptions
react-browser   deep_10     TBD         long-horizon browser stress test
```

### Acceptance Criteria

- Docs agree on latest validation status.
- Limitations are candid but not self-undermining.
- Technical report is readable without opening source files.
- README has one clean quickstart and one clean research-reproduction path.

### Portfolio Signal

This shows research taste: not just building, but explaining the benchmark's purpose, boundaries, and evidence.

## Workstream 8: Packaging And Repo Hygiene

### Problem

Before sharing the repo, it should look intentional and reproducible. Generated files and local artifacts should not distract from the benchmark.

### Build

Clean public repo state:

- Ensure `.env`, `.venv`, `node_modules`, caches, logs, and local run artifacts are ignored.
- Decide whether to include a small curated demo run or keep generated runs out of git.
- Keep `dist/` out unless publishing wheels from the repo requires it.
- Add a clean initial commit sequence.
- Confirm fresh clone instructions work.

Add a release script:

```text
scripts/release_check.sh
```

It should run the public release gate:

- environment shape check
- tests
- lint/typecheck
- frontend build
- suite validation
- oracle/null baselines
- demo generation check
- Docker config check

### Acceptance Criteria

- Fresh clone can run `scripts/bootstrap.sh` then `scripts/check.sh`.
- `git status` is clean after generated artifacts are removed or ignored.
- Release checklist matches actual commands.
- No secret-bearing files are tracked.

### Portfolio Signal

This matters more than it sounds. A world-building project with messy repo hygiene reads as a prototype; a clean repo reads as a shipped artifact.

## Workstream 9: Optional Normalized Persistence Layer

### Problem

The current SQLite JSON snapshot is a good MVP choice. For research purposes, it is acceptable. But if the project is positioned as a realistic organization simulator, normalized tables may eventually be valuable.

### Build

Do this only after the higher-signal work above.

Add normalized tables for:

- customers
- orders
- order items
- shipments
- refunds
- replacements
- tickets
- messages
- policies
- risk flags
- internal notes
- trace metadata

Keep JSON snapshot export for deterministic verifier comparisons.

### Acceptance Criteria

- Existing API responses remain compatible.
- Existing tasks and verifiers still run.
- Reset remains deterministic.
- Migration path is covered by tests.

### Portfolio Signal

This is useful for scale and realism, but it is not the first thing I would build. The current snapshot approach is defensible for a benchmark.

## Suggested Order Of Execution

I would build the next phase in this order:

1. Clean repo hygiene and align docs so the current artifact is shareable.
2. Add verifier side-effect scopes for stronger correctness.
3. Build the `deep_10` suite and required telemetry.
4. Upgrade interruption triggers and reporting.
5. Diversify seed scenarios and write the world bible.
6. Produce the public demo package.
7. Refresh the technical report and benchmark card.

This order gets the project into a shareable state quickly, then invests in the parts that most improve research depth.

## Concrete Two-Week Plan

### Days 1-2: Shareable Baseline

- Clean ignored/generated files.
- Align README, results, limitations, and technical report.
- Add `docs/demo_walkthrough.md` outline.
- Run `scripts/check.sh`.

Deliverable: a clean repo that can be sent privately.

### Days 3-5: Verifier Hardening

- Add allowed mutation scopes to task schema.
- Add side-effect verifier helpers.
- Update 10-15 representative tasks first.
- Add regression tests for wrong-order and extra-message failures.

Deliverable: stricter correctness model.

### Days 6-9: Deep Suite

- Author 10 long-horizon tasks.
- Add optional metadata for required app surfaces and minimum browser depth.
- Add route/app-surface telemetry to traces.
- Validate oracle-tool and null baselines.

Deliverable: `deep_10` suite with meaningful long-horizon workflows.

### Days 10-11: Interruption Upgrade

- Add `after_action` and `after_state_change` triggers.
- Update 3-5 interruption tasks to use richer triggers.
- Add report distinction between fired, observed, and handled.

Deliverable: more realistic dynamic environment.

### Days 12-13: Demo And Report

- Generate one passing demo and one failure demo.
- Write concise walkthroughs.
- Refresh benchmark card and technical report.
- Add result tables for `support_v0` and `deep_10`.

Deliverable: portfolio-ready research package.

### Day 14: Final Acceptance

- Run local gate.
- Run oracle/null baselines.
- Run keyed browser smoke.
- Run keyed browser suite if budget permits.
- Update `docs/results.md`.

Deliverable: final state suitable for applications and outreach.

## What I Would Avoid For Now

I would not prioritize:

- More than 50-60 total tasks before deepening the task quality.
- A large frontend redesign.
- Postgres migration.
- Multi-tenant deployment.
- Fine-tuning or RL integration.
- A generic company simulator beyond support operations.

Those could become useful later, but they do not address the current highest-leverage gap: making the world feel deep, dynamic, and research-legible.

## Application Framing

For an AI-lab world-building role, the strongest framing is:

> I built a self-hosted support-operations universe for evaluating browser and tool agents. The environment models policies, customer ambiguity, internal chat, risk flags, interruptions, durable state changes, and hidden verifiers. It includes deterministic reset, baseline agents, traces, videos, state diffs, and benchmark reports.

The next build should make that claim visually and empirically obvious. The best application materials would be:

- A short README with a one-command smoke run.
- A technical report explaining the environment and results.
- A demo walkthrough with video, trace, verifier, and state diff.
- A failure analysis showing why dynamic workplace events are hard for agents.
- A world bible showing how the support organization is modeled.

If these pieces are polished, SupportOps Universe becomes more than a coding project. It becomes evidence that you can design agent worlds with rules, state, uncertainty, and measurable outcomes.
