# Research Preview Polish Plan

This plan is for getting SupportOps Universe into a polished local research-preview state. The goal is not to publish, push, or announce anything yet. The goal is to make the repository clean, internally consistent, demo-ready, and credible as a portfolio artifact for AI-lab world-building and agent-evaluation roles.

## Target Outcome

By the end of this pass, the project should be easy to describe in one sentence:

> SupportOps Universe is a self-hosted simulated support organization where browser agents must navigate multiple internal apps, changing context, policy constraints, interruptions, and hidden state verifiers to complete durable workplace tasks.

The project should feel like a research preview, not a finished public benchmark. It should show strong environment-design judgment without overstating maturity.

## What Is Already Strong

- `support_v0` validates with 50 tasks across five benchmark categories.
- `deep_10` validates as a hard long-horizon suite with process requirements.
- The app has browser-accessible surfaces for inbox, CRM/customers, orders, tickets, policies, and internal chat.
- The benchmark loop includes deterministic seed/reset, hidden verifiers, trace logging, state diffs, metrics, reports, and baseline agents.
- Prior keyed runs show useful evidence for both breadth and depth:
  - `support_v0`: 50 browser episodes, 80% pass rate, 95.6% mean score.
  - `deep_10`: 10 browser episodes, 100% pass rate, 10.7 average browser actions, 5.4 app surfaces visited, and 100% interruption metrics.

The remaining work is polish, curation, and making the research story legible.

## Phase 1: Clean Local Release State

Do this before changing the story docs. A clean local state makes every later artifact more trustworthy.

### 1. Inspect the working tree

```bash
git status --short
find . -name '__pycache__' -type d | head
find . -name '.DS_Store' -type f
```

Expected decision:

- Keep source, tests, docs, task specs, scripts, and config files.
- Keep generated run artifacts only if they are intentionally part of the local demo package.
- Do not push or publish anything yet.

### 2. Confirm ignore hygiene

Check that these are ignored unless intentionally committed:

- `.env`
- `.venv/`
- `node_modules/`
- `.mypy_cache/`
- `.pytest_cache/`
- `.ruff_cache/`
- `__pycache__/`
- local SQLite files
- bulky run artifacts, unless preserved under a deliberate demo path

Use:

```bash
git check-ignore .env .venv .mypy_cache .pytest_cache .ruff_cache || true
```

### 3. Run the local release gate

```bash
scripts/release_check.sh
```

If time permits, run the fuller check:

```bash
scripts/check.sh
```

Record the result in `docs/results.md` with the date, command, and high-level outcome. Do not claim a command passed unless it actually passed in this workspace.

### 4. Verify readiness summary

```bash
uv run supportops acceptance-status --json
```

Expected:

- `ready_for_local_check: true`
- `ready_for_keyed_browser: true` if a model key is available
- `missing_preconditions: []`

If Docker is available:

```bash
uv run supportops acceptance-status --include-docker
scripts/run_docker_smoke.sh
```

If Docker is not available, state that clearly in the docs rather than hiding it.

## Phase 2: Make The Deep-Suite Story Central

The best portfolio signal is no longer "I built 50 tasks." The stronger story is:

> I built a simulated organization where long-horizon browser agents have to inspect multiple systems, handle dynamic events, avoid stale or conflicting guidance, and make correct durable state changes.

### 1. Reframe the README

Update the top of `README.md` so the first screen communicates:

- The simulated organization.
- The six app surfaces.
- Hidden state verifiers.
- Dynamic interruptions.
- The difference between `support_v0` breadth and `deep_10` depth.
- Local-only research-preview status.

Avoid making the README read like a SaaS product. It should read like an agent-environment artifact.

### 2. Strengthen the benchmark card

In `docs/benchmark_card.md`, make sure a reader can quickly find:

- Intended use: local agent-evaluation research and portfolio demonstration.
- Non-goals: not production support software, not a claim about real customer support operations, not a definitive model leaderboard.
- Task suites:
  - `support_v0`: breadth, 50 tasks.
  - `deep_10`: long-horizon process stress, 10 hard tasks.
- Evaluation basis: hidden verifier checks over final state, trace data, process metrics, and interruption handling.
- Known limitations.

### 3. Make process metrics visible

Where results are discussed, include both final correctness and process behavior:

- pass rate
- mean verifier score
- average browser actions
- average app surfaces visited
- required-app coverage
- browser-depth coverage
- interruption fire, observation, and handled rates

This makes the project feel like a world and workflow benchmark, not only a final-state checker.

## Phase 3: Build A Tight Demo Package

The demo should be small, inspectable, and high-signal. Do not try to demo everything.

### 1. Regenerate the demo suite

With a model key available:

```bash
scripts/prepare_demo_suite.sh
```

Also refresh the core smoke demo:

```bash
scripts/prepare_demo.sh refund_easy_001
```

Expected artifacts:

- `runs/demo/demo_suite_manifest.md`
- browser videos
- Playwright traces
- screenshots
- `trace.jsonl`
- `state_diff.json`
- `verifier.json`
- replay commands

### 2. Keep three demo episodes

Use exactly three examples in the main walkthrough:

1. `refund_easy_001`: passing core workflow.
2. `followup_hard_012`: dynamic interruption failure analysis.
3. `adversarial_archived_hard_041`: passing adversarial archived-policy case.

This set shows the core loop, the living-world event model, and policy-conflict handling.

### 3. Tighten `docs/demo_walkthrough.md`

For each demo, keep the structure consistent:

- What the agent was asked to do.
- What information was hidden or distributed across apps.
- What happened during the episode.
- What the verifier checked.
- What artifacts prove it.
- One sentence explaining why this matters for agent evaluation.

The failure demo is important. Keep it. A credible benchmark should produce interpretable failures, not only polished wins.

### 4. Add a local demo index

Create or update a small section in `README.md` that points to:

- `docs/demo_walkthrough.md`
- `runs/demo/demo_suite_manifest.md`
- `docs/example_trace.md`
- replay commands

Phrase this as local artifact inspection, not public hosting.

## Phase 4: Polish The Technical Report

The technical report should be short, concrete, and benchmark-like.

### 1. Recommended structure

Use this order in `docs/technical_report.md`:

1. Summary.
2. Motivation.
3. Environment design.
4. Task suites.
5. Agent interfaces and baselines.
6. Evaluation and hidden verifiers.
7. Trace and artifact schema.
8. Current results.
9. Failure analysis.
10. Limitations.
11. Next research steps.

### 2. Add a motivation section

Make the motivation specific:

- Many agents can answer support questions in text.
- Real support work requires durable state changes across systems.
- Agents must handle policy, ambiguity, interruptions, and stale information.
- SupportOps Universe tests those behaviors in a deterministic local environment.

### 3. Be explicit about what is measured

Separate:

- Outcome correctness: final state and verifier score.
- Process behavior: app surfaces visited, browser depth, interruptions observed and handled.
- Operational metrics: tool calls, model calls, latency, cost.

### 4. Include the best current evidence

Use the latest real runs from `docs/results.md`. Suggested phrasing:

```text
The current evidence should be read as a research-preview validation pass, not as a stable public leaderboard.
```

Then include:

- oracle-tool pass rates
- null failure rates
- latest keyed `support_v0` result
- latest keyed `deep_10` result
- one failure-analysis example

### 5. Link to limitations

The report should point directly to `docs/limitations.md`. Do not bury limitations at the end as boilerplate. They are part of the credibility story.

## Phase 5: Avoid Overclaiming

Use careful language everywhere.

### Good claims

- "research preview"
- "local benchmark environment"
- "self-hosted simulated support organization"
- "hidden verifier checks over deterministic state"
- "portfolio artifact for agent environment design"
- "current validation run"
- "illustrative baseline results"
- "failure modes are intended benchmark output"

### Claims to avoid

- "production-ready"
- "industry-standard benchmark"
- "realistic enough to replace human support evaluation"
- "proves model X is better than model Y"
- "solves support automation"
- "fully general workplace simulator"
- "complete company simulator"

### Suggested one-paragraph positioning

```text
SupportOps Universe is a local research-preview benchmark for browser and tool-using support agents. It simulates a support organization with inbox, CRM, orders, tickets, policy wiki, and internal chat surfaces. Agents are evaluated by hidden state verifiers, trace artifacts, process metrics, and interruption-handling checks. The current version is intended as a compact environment-design and agent-evaluation artifact, not a production support system or a definitive public leaderboard.
```

## Phase 6: Portfolio Readiness

This is the pass that makes the work legible to an AI-lab reviewer.

### 1. Create a short reviewer path

A reviewer should be able to inspect the project in this order:

1. `README.md`
2. `docs/benchmark_card.md`
3. `docs/demo_walkthrough.md`
4. `docs/technical_report.md`
5. `docs/results.md`
6. `docs/limitations.md`
7. `docs/world_bible.md`

Make sure those docs agree with each other on names, pass rates, suite sizes, and limitations.

### 2. Polish `docs/world_bible.md`

This matters for a world-building role. It should make the fake organization feel coherent.

Check that it clearly defines:

- company context
- customer segments
- product categories
- employee roles
- internal channels
- policy families
- event and interruption types
- common conflicts agents must resolve

Keep it concise. It should feel like an operating manual for the simulated world.

### 3. Add a "why this is world-building" section

Add this either to `docs/design.md` or `docs/world_bible.md`:

- The environment has roles, policies, communication channels, operational state, and changing events.
- The agent must reconcile conflicting sources of truth.
- The world changes during an episode.
- The hidden verifier checks whether the organization was durably changed in the correct way.

This connects the engineering work directly to the role you care about.

## Phase 7: Final Local Acceptance Pass

After the docs and demo package are polished, run the acceptance sequence again.

### Minimum final pass

```bash
scripts/release_check.sh
uv run supportops acceptance-status --json
scripts/prepare_demo_suite.sh
```

### Strong final pass

```bash
scripts/check.sh
scripts/final_acceptance.sh smoke refund_easy_001
scripts/run_browser_suite.sh deep_10
scripts/prepare_demo_suite.sh
```

### Full final pass if budget and Docker are available

```bash
scripts/final_acceptance.sh all support_v0
SUPPORTOPS_REQUIRE_DOCKER=1 scripts/final_acceptance.sh all support_v0
scripts/run_browser_suite.sh deep_10
scripts/prepare_demo_suite.sh
```

Update `docs/results.md` only with commands that actually ran and passed.

## Done Criteria

Call the research-preview polish complete when all of these are true:

- The repo has a clean local release state.
- `scripts/release_check.sh` passes.
- `acceptance-status` reports no missing local preconditions.
- `support_v0` and `deep_10` validate.
- The demo suite has been regenerated and has a readable manifest.
- `docs/demo_walkthrough.md` links to the intended local artifacts.
- `docs/technical_report.md` clearly explains design, evaluation, results, and limitations.
- `docs/benchmark_card.md` states intended uses and non-goals.
- `docs/results.md` reflects the latest actually-run commands.
- The README leads with the benchmark/world story rather than setup details.
- The project is described as a research preview, not a finished public benchmark.

## Recommended Next Edits

Start with these files, in this order:

1. `README.md`: reframe the first screen around the environment and suites.
2. `docs/benchmark_card.md`: clarify intended use, non-goals, suites, metrics, and limitations.
3. `docs/demo_walkthrough.md`: tighten the three-demo narrative.
4. `docs/technical_report.md`: expand from a status note into a compact benchmark report.
5. `docs/results.md`: update only after rerunning validation.
6. `docs/world_bible.md`: make the simulated organization more legible.
7. `docs/limitations.md`: make limitations concrete and reviewer-friendly.

Do not push to GitHub during this phase. Treat this as a local research-preview hardening pass.
