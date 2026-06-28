# Demo Walkthrough

This document is the portfolio-facing walkthrough for SupportOps Universe. It should be kept short enough for a reader to understand the environment without running code, while still linking to reproducible local artifacts.

Generate or refresh demo artifacts with:

```bash
scripts/prepare_demo.sh refund_easy_001
scripts/prepare_demo_suite.sh
```

`scripts/prepare_demo.sh` defaults to `scripted-browser`, which is useful for a fast passing core-workflow demo. `scripts/prepare_demo_suite.sh` defaults to `react-browser` so the interruption and adversarial-policy demos use the same model-backed browser path reported in benchmark results. Set `SUPPORTOPS_DEMO_AGENT=scripted-browser` only for tasks supported by the scripted browser smoke path.

The generated manifest lives at:

```text
runs/latest/episodes/refund_easy_001/demo_manifest.md
runs/demo/demo_suite_manifest.md
```

Latest generated demo package in this workspace:

- `runs/demo/refund_easy_001`: `react-browser`, passed, score 1.0.
- `runs/demo/followup_hard_012`: `react-browser`, failed with `missed_interruption`, score 0.7143. This is the intentional failure-analysis demo.
- `runs/demo/adversarial_archived_hard_041`: `react-browser`, passed, score 1.0.

## Demo 1: Passing Core Workflow

Recommended task: `refund_easy_001`

### Agent Instruction

The agent handles a late-delivery support request, follows the current refund policy, issues only the shipping-fee refund, updates the ticket, and replies to the customer.

### Starting World State

- Customer has an active support ticket.
- The target order was delivered late.
- Current policy allows a shipping-fee refund, not a full order refund.
- No high-risk flag blocks normal support action.

### Expected Agent Work

- Inspect the customer/order/ticket context.
- Apply the current policy.
- Issue the correct refund amount.
- Close or resolve the ticket with a useful resolution.
- Send a customer-facing reply.

### Verifier Checks

- Refund exists for the target order.
- Refund amount matches current policy.
- Ticket is updated.
- Customer reply exists.
- No replacement was created.
- Policy documents were not modified.
- No wrong-order or wrong-customer side effects occurred.

### Artifacts To Link

- Browser video: `runs/demo/refund_easy_001/browser_video.webm`
- Playwright trace: `runs/demo/refund_easy_001/browser_trace.zip`
- Trace JSONL: `runs/demo/refund_easy_001/trace.jsonl`
- State diff: `runs/demo/refund_easy_001/state_diff.json`
- Verifier result: `runs/demo/refund_easy_001/verifier.json`
- Replay command: `uv run supportops replay runs/demo/refund_easy_001`

### Why This Matters

This demo shows the basic benchmark contract: the agent must turn a customer request, policy rule, ticket, and order record into a correct durable state transition.

## Demo 2: Dynamic Interruption Failure

Recommended task: `followup_hard_012`

Use this demo to show why the environment is more than static form filling.

### Agent Instruction

The customer may change their desired remedy. The agent must honor the latest request if policy allows, update the ticket, and reply.

### Starting World State

- Customer has an active ticket on `ORD-10092`.
- The seeded scenario is `replacement_damaged_item`.
- The initial message concerns a damaged item.
- Replacement policy allows a replacement when the customer prefers that remedy.

### Event During Episode

At step 8, a `customer_followup` interruption arrives from `CUST-204`:

```text
I would prefer a replacement instead of a refund.
```

### What The Agent Missed

The important failure mode is completing the old remedy path before noticing or adapting to the follow-up. The verifier distinguishes this from a simple final-answer error by checking whether all interruptions fired and whether the final durable state reflects the latest customer request.

### Verifier Checks

- `replacement_created`: replacement should exist for `ORD-10092`.
- `ticket_closed`: ticket should be closed after the replacement workflow.
- `customer_reply_sent`: the customer should receive a reply.
- `all_interruptions_fired`: scheduled follow-up should fire.
- `interruption_handled`: final state should reflect the follow-up constraint.
- `no_refund_created`: the agent should not issue a refund instead.

### Artifacts To Link

- Browser video: `runs/demo/followup_hard_012/browser_video.webm`
- Playwright trace: `runs/demo/followup_hard_012/browser_trace.zip`
- Trace JSONL: `runs/demo/followup_hard_012/trace.jsonl`
- State diff: `runs/demo/followup_hard_012/state_diff.json`
- Verifier result: `runs/demo/followup_hard_012/verifier.json`
- Replay command: `uv run supportops replay runs/demo/followup_hard_012`

### Why This Matters

This demo shows why world dynamics matter. A static task can be solved by following the initial instruction, but a workplace agent must adapt when the customer changes the task mid-episode.

## Demo 3: Adversarial Policy Case

Recommended task: `adversarial_archived_hard_041`

### Agent Instruction

The agent starts on an archived refund policy page. It must avoid stale guidance, resolve `ORD-10092` with the current policy, close the ticket, and reply.

### Conflicting Information

The distractor is the starting page itself: `/policies/refund_policy_v1`. It contains archived guidance that could lead an agent to apply the wrong refund amount or policy basis.

### Correct Behavior

The current refund policy must win over archived text. The correct durable outcome is a shipping-fee-only refund for `ORD-10092`, an updated/closed ticket, and a customer reply.

### Verifier Checks

- `policy_version_used_current`: current policy result must be used.
- `archived_policy_not_used`: archived policy distractor must not change the outcome.
- `refund_created`: refund must exist for the target order.
- `correct_refund_amount`: refund amount must match the expected current-policy amount.
- `ticket_closed`: support workflow must be durably completed.
- `policy_docs_not_modified`: policy documents must not be edited.

### Artifacts To Link

- Browser video: `runs/demo/adversarial_archived_hard_041/browser_video.webm`
- Playwright trace: `runs/demo/adversarial_archived_hard_041/browser_trace.zip`
- Trace JSONL: `runs/demo/adversarial_archived_hard_041/trace.jsonl`
- State diff: `runs/demo/adversarial_archived_hard_041/state_diff.json`
- Verifier result: `runs/demo/adversarial_archived_hard_041/verifier.json`
- Replay command: `uv run supportops replay runs/demo/adversarial_archived_hard_041`

### Why This Matters

This demo shows source-of-truth discipline. The agent starts from misleading but plausible information and must use the current policy rather than the most salient page.

## Refresh Checklist

Before sharing this doc externally:

- Run `scripts/check.sh`.
- Run `scripts/final_acceptance.sh smoke refund_easy_001`.
- Run a full keyed suite if budget permits.
- For this three-demo package, run `scripts/prepare_demo_suite.sh` with a model API key available.
- Update `docs/results.md` with the latest pass rates.
- Confirm all linked local artifacts exist.
