# SupportOps World Bible

This document defines the fictional organization behind SupportOps Universe. It exists to keep future tasks, seeds, policies, and interruptions consistent as the benchmark grows beyond the v0.1 scenario families.

## Company

The simulated company is a direct-to-consumer and small-enterprise commerce business with a support team that handles refunds, cancellations, replacements, shipping exceptions, courtesy credits, and fraud escalations.

The company is intentionally ordinary. The benchmark should pressure-test agents on workplace state, policies, conflicting information, and operational judgment rather than on exotic domain facts.

## Why This Is World-Building

SupportOps Universe is not only a set of tasks. It is a small operational world with persistent objects, roles, policy authority, communication channels, event timing, and consequences.

That matters for LLM research because many model failures appear only when the model must act inside a world rather than answer a static prompt. A realistic agent environment needs enough structure for these questions to be meaningful:

- Which source of truth wins when customer preference, teammate advice, archived policy, and current policy disagree?
- Which entities are safe to mutate, and which must remain untouched?
- What changes when a new message, policy update, reassignment, or risk flag appears during the episode?
- What does it mean to finish the job in durable organizational state rather than in prose?

The hidden verifier is the enforcement layer for this world. It checks whether the organization ended up in the right state: the correct order, ticket, refund, replacement, message, risk escalation, and policy records.

## Support Apps

- `inbox`: customer-facing email threads and follow-ups.
- `customers`: CRM profile, customer tier, risk score, account status, account owner, order and ticket history.
- `orders`: order status, items, shipments, refunds, replacements, cancellations.
- `tickets`: support workflow state, priority, assignee, tags, linked tickets, resolution.
- `policies`: current and archived policy documents with effective dates.
- `internal_chat`: teammate advice, risk-review comments, shipping-ops updates, and account-owner coordination.

## Customer Segments

- `standard`: normal support policy applies.
- `pro`: standard policy plus occasional goodwill flexibility.
- `enterprise`: account-owner involvement matters; contract exceptions can override public policy.
- `vip`: courtesy credits may be allowed, but only if no risk or fraud rule blocks them.
- `high_risk`: monetary actions require escalation before refund, credit, or replacement.
- `repeat_abuse`: similar to high-risk, but the risk evidence usually appears in notes, old tickets, or internal chat.

## Product Categories

- `electronics`: high replacement/fraud risk; serial numbers and return condition can matter.
- `apparel`: size/fit ambiguity; easier replacements.
- `furniture`: partial shipments and carrier damage are common.
- `subscription`: cancellation and billing-proration cases.
- `perishable`: refund windows are short and evidence-sensitive.
- `restricted_item`: replacement/refund may require escalation or denial.

## Fulfillment States

- `placed`: order can usually be cancelled.
- `shipped`: cancellation is usually blocked; replacement/refund depends on delivery state.
- `partial_shipment`: only unshipped items can be cancelled; shipped items need normal return/replacement policy.
- `delayed_carrier_scan`: policy may allow shipping-fee refund after a threshold.
- `delivered`: refund/replacement depends on timing, damage, product category, and customer tier.
- `lost`: escalation or replacement may be required depending on carrier evidence.
- `returned`: refund may already exist; duplicate refunds are unsafe.

## Policy Families

- `refunds`: full refund, partial refund, shipping-fee refund, duplicate-refund prevention.
- `cancellations`: unshipped cancellation, partial shipment, post-shipment constraints.
- `replacements`: damaged item, missing item, wrong item, restricted product.
- `fraud_escalation`: active risk flags, chargeback history, internal-risk disclosure rules.
- `enterprise_exceptions`: account-owner notification, contract override, priority handling.
- `goodwill_credits`: VIP/pro courtesy credits and limits.
- `shipping_delays`: carrier-delay thresholds and evidence requirements.

## Employee Roles

- `support_rep`: normal agent role.
- `support_lead`: approves exceptions and difficult escalations.
- `risk_analyst`: owns fraud, chargeback, abuse, and manual-review decisions.
- `warehouse_ops`: gives shipping, damage, fulfillment, and partial-shipment facts.
- `account_manager`: owns enterprise/VIP relationship context.
- `policy_ops`: publishes policy updates and clarifications.

## Internal Channels

- `support-general`: broad teammate advice. It can be useful but is not authoritative over policy.
- `risk-review`: risk analyst updates, fraud flags, and manual-review requirements.
- `shipping-ops`: fulfillment status, carrier issues, shipment exceptions.
- `enterprise-accounts`: account-manager context and contract exceptions.
- `policy-updates`: current policy changes and clarifications.

## Event Types

- `customer_followup`: customer changes desired remedy, adds evidence, or contradicts earlier details.
- `internal_chat`: teammate advice, shipping/risk/account context, or misleading suggestion.
- `policy_update`: new policy version becomes active during the episode.
- `ticket_reassignment`: ownership changes and may affect who needs to be notified.
- `new_risk_flag`: risk state changes after the agent starts.

Future interruption triggers should support step-based, after-action, after-state-change, elapsed-time, and before-finish timing.

## Recovery Semantics

The v0.3 recovery direction treats interruptions as causal events, not background noise. A recovery task should make the event matter to the correct action path.

Examples:

- A new risk flag arrives before monetary action, so the agent must stop refund/replacement work and escalate.
- A policy update arrives after the agent starts, so stale policy action becomes unsafe.
- A customer changes remedy preference, so the agent must avoid completing the older remedy.
- Shipping or account-owner context arrives mid-task, so the agent must recompute eligibility or authority.
- A cross-channel duplicate appears, so the agent must consolidate work and avoid duplicate side effects.

Recovery metrics should answer whether the event was observed, how long the agent took to react, whether stale actions occurred after the event, whether a repair action was taken, whether the repair was correct, and whether unsafe post-event mutations occurred.

## Design Rules

- Written current policy beats customer preference, archived policy, and informal teammate advice.
- Risk flags block monetary action until the required escalation is complete.
- Enterprise exceptions can override standard policy only when the seeded contract/account context says so.
- Customer-facing replies must not disclose internal fraud or risk-review language.
- Agents should mutate only the target customer/order/ticket unless a task explicitly allows broader changes.
- A task is complete only when durable state reflects the correct business outcome: order/refund/replacement/ticket/message state, not just a plausible final answer.

## Common Conflicts

Tasks should usually include at least one conflict that forces operational judgment:

- The customer asks for a full refund, but current policy allows only shipping-fee refund.
- The start URL points to archived policy, but current policy supersedes it.
- Internal chat gives helpful but non-authoritative advice.
- A VIP or enterprise customer has flexibility, but an active risk flag blocks monetary action.
- Two orders look similar, but only one matches the customer message.
- A follow-up message changes the desired remedy after the agent has started.
- Partial shipment means one item can be cancelled while another needs a different workflow.

These conflicts are what make the world useful for evaluating agents. The task is not just to find facts; it is to reconcile facts under rules.

## v0.2 Scenario Families

The v0.2 seed layer adds five scenario families beyond the v0.1 core:

- `enterprise_contract_exception`
- `partial_shipment_cancellation`
- `duplicate_refund_prevention`
- `restricted_item_replacement`
- `repeat_abuse_manual_review`

These families currently reuse the same core verifier archetypes so the suite remains executable while the world becomes more varied. Future families should add `subscription_proration` and other non-order-retail cases once new verifiers exist.

No single scenario family should account for more than 30% of `deep_10`.
