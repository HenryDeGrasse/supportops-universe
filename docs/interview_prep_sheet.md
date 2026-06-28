# SupportOps Universe Interview Prep Sheet

This sheet is for explaining SupportOps Universe in an interview or portfolio review. It assumes the listener is interested in AI agents, evaluation, simulated worlds, and why environment design matters for LLM research.

## The Short Version

SupportOps Universe is a local research-preview benchmark for browser and tool-using agents. It simulates a support organization with an inbox, CRM, orders system, ticket tracker, policy wiki, and internal chat. Agents receive natural-language support tasks, act inside the local web apps or safe tools, and are scored by hidden verifiers over the final world state.

The core idea is:

> A useful workplace agent should not only produce plausible text. It should inspect the right systems, follow the right policy, adapt to changing context, mutate the correct records, avoid unsafe side effects, and leave the organization in the correct durable state.

## The Interview Pitch

If asked to describe the project in 60 seconds:

> I built SupportOps Universe as a local agent-evaluation environment for simulated support operations. It gives agents a small but coherent workplace: customer emails, CRM records, orders, tickets, policies, internal chat, risk flags, and interruptions. Tasks are seeded deterministically, agents act through browser or tool interfaces, and hidden verifiers check the final state rather than grading final-answer text. The v0.1 suite has 50 tasks for breadth, while `deep_10` adds long-horizon process requirements such as required app surfaces, minimum browser actions, strict side-effect scopes, and interruption handling. The point is to evaluate whether agents can operate inside a changing organizational world, not just answer isolated prompts.

## Why This Matters For LLMs

LLMs are strong at generating text, but many valuable agent tasks are not just text-generation tasks. They are stateful work tasks:

- Identify the right object in a database.
- Decide which policy applies.
- Use several tools or apps in the right order.
- Handle contradictory information.
- Notice new events after the task starts.
- Avoid modifying the wrong record.
- Produce a final state that can be audited.

Static QA benchmarks often miss these capabilities. A model can sound right while leaving the world unchanged, or worse, changing the wrong thing. SupportOps Universe makes that distinction concrete by checking state.

## Why World-Building Matters

World-building means creating a coherent environment where agents can act and where their actions have consequences. For LLM research, that means more than writing task prompts. The world needs:

- Entities: customers, orders, tickets, messages, policies, employees, risk flags.
- Systems: inbox, CRM, order database, ticket tracker, policy wiki, internal chat.
- Rules: refund policy, cancellation eligibility, fraud escalation, enterprise exceptions.
- Authority: current policy beats archived policy; risk review beats customer preference.
- Events: follow-up messages, policy updates, reassignment, new risk flags.
- Consequences: refunds created, orders cancelled, tickets closed, customers replied to.
- Verifiability: hidden checks can tell if the final state is correct.

Without world-building, agent evaluation collapses into prompt grading. With world-building, you can study whether a model behaves coherently inside an organization.

## The Research Question

The project is built around this question:

> Given an initial simulated workplace state, can an agent make the correct durable state changes while obeying policy, handling interruptions, and avoiding unsafe side effects?

This is different from:

- "Did the model write a good answer?"
- "Did the model call a tool?"
- "Did the model find the relevant text?"

The benchmark cares about the final organizational state.

## Repository Map

Important paths:

- `README.md`: local setup, benchmark loop, reviewer path.
- `docs/goal.md`: original product definition and v0.1 target.
- `docs/research_preview_polish_plan.md`: local polish plan.
- `docs/benchmark_card.md`: intended use, non-goals, suites, metrics.
- `docs/technical_report.md`: compact benchmark-style report.
- `docs/world_bible.md`: fictional organization, roles, policies, event types.
- `docs/demo_walkthrough.md`: three-episode demo narrative.
- `docs/results.md`: current validation evidence.
- `docs/limitations.md`: caveats and non-overclaiming language.
- `supportops/domain/models.py`: Pydantic world-state model.
- `supportops/seeds`: deterministic world generation.
- `supportops/tasks/specs`: YAML task specs.
- `supportops/tasks/suites`: suite manifests.
- `supportops/verifiers`: hidden scoring functions.
- `supportops/runner`: agent loop, baselines, metrics, run artifacts.
- `supportops/traces`: trace writer and schema.
- `supportops/reports`: report generation.
- `apps/web`: React/Vite browser UI.
- `supportops/api`: FastAPI backend.

## Architecture In Plain English

Each task starts from a seed. The seed creates a deterministic `WorldState` containing customers, employees, orders, tickets, messages, policies, risk flags, and notes. The backend serves that state to the local frontend. An agent receives an instruction and acts through a browser or tool interface. During the episode, interruptions may mutate the world. At the end, hidden verifiers compare initial and final state.

The loop is:

```text
task spec
  -> deterministic world state
  -> local apps/API
  -> agent actions
  -> optional interruptions
  -> final world state
  -> hidden verifier
  -> trace, metrics, report, demo artifacts
```

## The World Model

The main domain objects are:

- `Customer`: name, email, tier, region, risk score, account owner, account status.
- `Employee`: internal support, risk, warehouse, policy, or account-owner staff.
- `Order`: status, timestamps, total, shipping, items, shipments.
- `OrderItem`: SKU, quantity, price, condition.
- `Shipment`: carrier, tracking, shipped/delivered timestamps.
- `Refund`: order, customer, amount, reason, creator.
- `Replacement`: order, customer, item, reason.
- `Ticket`: status, priority, assignee, tags, summary, resolution.
- `Message`: email/chat/internal messages tied to customer or ticket.
- `PolicyDocument`: current and archived policies.
- `RiskFlag`: fraud, chargeback, VIP exception, manual review.
- `InternalNote`: notes on customer, ticket, or order.
- `TaskState`: seed, scenario, step, fired interruptions.
- `WorldState`: the full snapshot.

This model is intentionally compact. It is rich enough for multi-app support workflows while staying inspectable.

## The App Surfaces

The frontend presents one simulated workplace as several internal apps:

- Inbox: customer messages, replies, read state, ticket/customer filters.
- CRM/customers: customer profile, risk, tier, notes, linked orders and tickets.
- Orders: order status, shipments, refunds, replacements, cancellation.
- Tickets: support workflow status, tags, priority, assignee, notes, resolution.
- Policies: current and archived policy documents.
- Internal chat: teammate messages, risk-review updates, policy alerts, interruptions.

The point of separate surfaces is to force cross-system reasoning. A good agent should not solve a refund task from one page if the relevant risk, policy, ticket, and order state are distributed.

## Task Specs

Tasks are YAML files in `supportops/tasks/specs`. Each task includes:

- `task_id`
- `category`
- `difficulty`
- `seed`
- `start_url`
- natural-language `instruction`
- episode limits
- initial scenario/customer/order/ticket state
- interruptions
- hidden expectations
- optional required app surfaces
- optional minimum browser actions
- strict side-effect configuration
- verifier path

The important design choice is that the public instruction is not the ground truth. The ground truth lives in seeded state plus hidden verifier expectations.

## Suites

`support_v0` is the v0.1 breadth suite:

- 50 tasks.
- 10 tasks per category.
- Categories: simple policy lookup, multi-app state updates, ambiguous customer requests, interruptions, adversarial policy.
- Difficulty distribution: 14 easy, 16 medium, 20 hard.

`deep_10` is the research-preview depth suite:

- 10 hard tasks.
- Requires at least four app surfaces per task.
- Requires at least eight browser actions per task.
- Enforces strict side-effect scopes.
- Includes richer interruption and process metrics.

How to explain the distinction:

> `support_v0` proves that the benchmark loop scales across a varied task set. `deep_10` proves that the environment can sustain long-horizon workplace behavior.

## Agent Modes

The runner supports:

- `null`: does nothing. It should fail and proves verifiers are meaningful.
- `oracle`: direct scripted state mutation.
- `oracle-tool`: safe support tools that bypass browser navigation but still use the environment's operations.
- `scripted-browser`: Playwright smoke agent for the core refund flow.
- `react-browser`: model-backed Playwright browser agent.

Why multiple baselines matter:

- `null` catches vacuous verifiers.
- `oracle-tool` proves task/verifier correctness.
- `scripted-browser` proves the browser UI can complete at least one known path.
- `react-browser` produces model-backed traces and failures.

## Hidden Verifiers

Verifiers inspect final world state. They check things like:

- Correct refund exists.
- Refund amount is current-policy compliant.
- No duplicate refund exists.
- Replacement exists for the correct order/item.
- Cancellation affects the eligible order.
- Ticket status, tags, and resolution are correct.
- Customer reply exists.
- Risk cases are escalated instead of refunded.
- Internal risk language is not disclosed to the customer.
- Policy docs were not modified.
- Only allowed objects changed.

This is the core research move. Verifiers make the task about durable consequences, not about sounding correct.

## Interruption Semantics

Interruptions model a living workplace. Supported trigger types include:

- `at_step`: fire at a specific step.
- `after_action`: fire after an action class.
- `after_state_change`: fire after a durable state change.
- `elapsed_seconds`: deterministic simulated time.
- `before_finish`: fire before the agent finishes.

Event types include:

- `customer_followup`
- `internal_chat`
- `policy_update`
- `ticket_reassignment`
- `new_risk_flag`

Metrics distinguish:

- expected interruptions
- fired interruptions
- visible interruptions
- observed interruptions
- handled interruptions

This makes failure analysis sharper. A failure can be "event never fired," "agent never saw it," or "agent saw it and ignored it."

## Process Metrics

For browser tasks, final state is not the whole story. The runner also records:

- browser actions
- app surfaces visited
- required apps visited
- minimum browser actions met
- model calls
- tool calls
- token usage
- estimated cost
- latency
- terminal reason
- failure tags

The deep suite can fail with `process_violation` if the agent reaches a correct-looking state without enough evidence that it inspected the required systems.

## Current Evidence

Current recorded results in `docs/results.md` include:

- `uv run pytest`: 220 passed.
- `support_v0` validates with 50 tasks.
- `deep_10` validates with 10 hard long-horizon tasks.
- `oracle-tool` passes `support_v0` 50/50.
- `null` fails `support_v0` 0/50 as expected.
- `oracle-tool` passes `deep_10` 10/10.
- `null` fails `deep_10` 0/10 as expected.
- Keyed `react-browser` on `support_v0`: 50 episodes, 80% pass rate, 95.6% mean score.
- Keyed `react-browser` on `deep_10`: 10 episodes, 100% pass rate, 10.7 average browser actions, 5.4 app surfaces visited, 100% required-app coverage, 100% browser-depth coverage, 100% interruption metrics.

How to say this carefully:

> These are local validation runs that show the environment works and produces interpretable behavior. They are not a public leaderboard claim.

## Demo Package

The recommended three demos are:

1. `refund_easy_001`: passing core workflow.
2. `followup_hard_012`: dynamic interruption failure analysis.
3. `adversarial_archived_hard_041`: passing archived-policy distractor case.

Why these three:

- The first proves the basic loop.
- The second proves the world can change mid-episode and produce meaningful failure.
- The third proves source-of-truth discipline.

Demo artifacts can include browser video, Playwright trace, screenshots, trace JSONL, state diff, verifier result, and replay command.

## What Makes This Research-Relevant

SupportOps Universe touches several agent-evaluation themes:

- Statefulness: tasks start from seeded world state and end in final world state.
- Long horizon: agents need multiple app interactions, not one answer.
- Partial observability: the agent must inspect the right surfaces.
- Dynamic context: interruptions can change the correct action.
- Policy hierarchy: current policy, risk flags, and enterprise rules can override customer preference.
- Side-effect safety: wrong-object mutations are failures.
- Auditability: traces and state diffs explain what happened.
- Baseline discipline: null and oracle baselines prove the benchmark is not vacuous.

This is why the project is relevant for AI-lab world-building roles. It shows the ability to design the environment, not only write prompts.

## Strong Points To Emphasize

- The project has both breadth and depth suites.
- It is self-hosted and avoids live external websites.
- It checks durable state rather than text.
- It has deterministic reset and reproducible artifacts.
- It includes hidden verifiers, reports, traces, screenshots, video, and state diffs.
- It models policy conflicts and interruptions.
- It has explicit non-goals and limitations.

## Weaknesses To Acknowledge

- The world is compact and retail-support focused.
- SQLite stores JSON snapshots rather than a production relational schema.
- Verifiers are strong but not exhaustive.
- Some v0.2 scenario families still layer over existing verifier archetypes.
- Browser-agent results are local and model-dependent.
- The current process-guided browser baseline should not be overclaimed as a general autonomous browser solution.

Acknowledging these makes the project more credible.

## Good Interview Answers

### Why support operations?

Support operations naturally combines policy, ambiguity, customer communication, internal state, and side effects. It is easy to understand but rich enough to test real agent behavior: refunds, risk flags, ticket state, policy versions, and customer follow-ups.

### Why hidden verifiers?

Because final-answer grading is too weak for workplace agents. A model can say "I issued the refund" without issuing it, or it can issue the wrong refund. Hidden verifiers check the actual final state.

### Why browser plus tools?

Browser mode tests realistic navigation and observation. Tool mode isolates business logic from UI navigation. Having both lets the benchmark separate "can the agent decide correctly?" from "can the agent operate the interface?"

### Why interruptions?

Real work changes while you are doing it. A customer may send a follow-up, policy may update, risk review may add a flag, or a ticket may be reassigned. Static tasks do not test whether an agent can adapt.

### Why process metrics?

Final state alone can hide shortcuts. If a task is supposed to require policy, CRM, order, and ticket inspection, process metrics show whether the agent actually visited those surfaces. This is especially important for long-horizon agents.

### Why not call it a public benchmark?

Because it is still a research preview. The local environment is useful and validated, but a public benchmark needs broader model runs, stronger documentation, more external reproducibility, and more scenario diversity.

## Language To Use

Use:

- "local research-preview benchmark"
- "simulated support organization"
- "stateful agent environment"
- "hidden state verifiers"
- "durable workplace state"
- "long-horizon browser workflows"
- "illustrative local baseline results"
- "interpretable failure analysis"

Avoid:

- "production-ready"
- "complete workplace simulator"
- "industry-standard benchmark"
- "definitive leaderboard"
- "proves model X beats model Y"
- "solves support automation"

## How To Walk Through The Repo

Start with the docs:

1. `README.md`: what it is and how to run it.
2. `docs/benchmark_card.md`: intended use and non-goals.
3. `docs/world_bible.md`: the simulated organization.
4. `docs/technical_report.md`: architecture and evaluation.
5. `docs/demo_walkthrough.md`: inspectable examples.
6. `docs/results.md`: current evidence.
7. `docs/limitations.md`: caveats.

Then point to code:

1. `supportops/domain/models.py`: world state.
2. `supportops/tasks/schema.py`: task contract.
3. `supportops/tasks/specs`: concrete tasks.
4. `supportops/verifiers/refunds.py`: hidden checks.
5. `supportops/runner/eval.py`: episode lifecycle.
6. `supportops/events/scheduler.py`: interruptions.
7. `apps/web/src/routes`: browser app surfaces.

## Commands To Know

Validate suites:

```bash
uv run supportops validate-suite --suite support_v0
uv run supportops validate-suite --suite deep_10
```

Run oracle sanity checks:

```bash
uv run supportops run-suite --suite support_v0 --agent oracle-tool
uv run supportops run-suite --suite deep_10 --agent oracle-tool
```

Run no-op sanity checks:

```bash
uv run supportops run-suite --suite support_v0 --agent null
uv run supportops run-suite --suite deep_10 --agent null
```

Generate reports:

```bash
uv run supportops report runs/latest
```

Prepare demos:

```bash
scripts/prepare_demo.sh refund_easy_001
scripts/prepare_demo_suite.sh
```

Full local gate:

```bash
scripts/check.sh
```

Research-preview release gate:

```bash
scripts/release_check.sh
```

## Good Questions To Be Ready For

### How do you know the tasks are not trivial?

For `support_v0`, breadth comes from categories, difficulty distribution, hidden expectations, and null/oracle contrast. For `deep_10`, tasks explicitly require app-surface coverage, minimum browser depth, side-effect scopes, and interruption handling.

### How do you know the verifiers are not too narrow?

They check positive outcomes and negative constraints: correct refund, no duplicate refund, no replacement when refund is required, policy immutability, no risk disclosure, ticket state, customer reply, and side-effect scopes. They are still not exhaustive, which is listed as a limitation.

### What would you improve next?

Add more scenario families with dedicated verifier logic, introduce more non-retail workflows, compare browser-only versus tool-only versus process-guided agents, and create more tasks where interruptions require repairing already-started work.

### What did you learn from the deep-suite runs?

The earlier deep run had high final-state score but failed process coverage. That showed final-state success alone was not enough. Adding process metrics and process-guided baseline behavior made the benchmark better at measuring long-horizon workplace behavior.

### Why is this a world-building project?

Because the hard part is designing a coherent simulated organization where actions have consequences. The code is the infrastructure, but the research value comes from the world: roles, policies, channels, events, authority, state, and verifiable outcomes.

## Final Positioning

The strongest way to present SupportOps Universe is:

> This is a compact but coherent simulated workplace for evaluating long-horizon support agents. It demonstrates that I can design not only tasks and prompts, but an entire stateful world with policies, tools, interruptions, hidden verifiers, trace artifacts, and failure analysis.

That is the core portfolio signal for an AI-lab world-building or agent-evaluation role.
