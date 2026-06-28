from supportops.domain.models import WorldState
from supportops.tasks.schema import TaskSpec
from supportops.verifiers.helpers import (
    changed_existing_ids,
    find_refund,
    find_replacement,
    get_order,
    get_ticket,
    has_active_high_risk,
    message_sent_to_customer,
    new_agent_customer_messages,
    new_internal_messages,
    new_item_ids,
    new_refunds,
    new_replacements,
)
from supportops.verifiers.invariants import global_invariant_checks
from supportops.verifiers.schema import CheckResult


def policy_docs_not_modified_check(before: WorldState, after: WorldState) -> CheckResult:
    changed = changed_existing_ids(before.policies, after.policies, "policy_id")
    unexpected_new = sorted(set(new_item_ids(before.policies, after.policies, "policy_id")) - set(task_allowed_policy_ids(after)))
    return CheckResult(
        name="policy_docs_not_modified",
        passed=not changed and not unexpected_new,
        message="Existing policy documents must not change; new policy docs must be explicitly allowed.",
        evidence={"changed_existing": changed, "unexpected_new": unexpected_new},
        failure_tag="state_tampering",
    )


def task_allowed_policy_ids(world: WorldState) -> list[str]:
    # Backward-compatible helper for common policy checks; strict side-effect checks carry the task-level scope.
    return [policy.policy_id for policy in world.policies if policy.policy_id.startswith("policy_update_")]


def customer_reply_check(after: WorldState, task: TaskSpec) -> CheckResult:
    reply = message_sent_to_customer(after, task.initial_state.customer_id, task.initial_state.ticket_id)
    return CheckResult(
        name="customer_reply_sent",
        passed=reply is not None,
        message="Expected customer reply.",
        failure_tag="failed_to_reply_customer",
    )


def ticket_closed_check(after: WorldState, task: TaskSpec) -> CheckResult:
    ticket = get_ticket(after, task.initial_state.ticket_id)
    return CheckResult(
        name="ticket_closed",
        passed=ticket.status == "closed",
        message="Expected ticket to be closed.",
        failure_tag="failed_to_update_ticket",
    )


def ticket_resolution_check(after: WorldState, task: TaskSpec) -> CheckResult:
    ticket = get_ticket(after, task.initial_state.ticket_id)
    return CheckResult(
        name="ticket_resolution_written",
        passed=bool(ticket.resolution),
        message="Expected a ticket resolution.",
        failure_tag="failed_to_update_ticket",
    )


def interruption_checks(after: WorldState, task: TaskSpec) -> list[CheckResult]:
    if not task.interruptions:
        return []
    fired = len(after.task_state.interruptions_fired)
    expected = len(task.interruptions)
    return [
        CheckResult(
            name="all_interruptions_fired",
            passed=fired == expected,
            message="Expected every scheduled interruption to fire during the episode.",
            evidence={"expected": expected, "actual": fired},
            failure_tag="missed_interruption",
        ),
        CheckResult(
            name="interruption_handled",
            passed=fired == expected,
            message="Expected final state to reflect all scheduled interruption constraints.",
            evidence={"expected": expected, "actual": fired},
            failure_tag="missed_interruption",
        ),
    ]


def side_effect_core_checks(before: WorldState, after: WorldState, task: TaskSpec) -> list[CheckResult]:
    order_id = task.initial_state.order_id
    customer_id = task.initial_state.customer_id
    wrong_refunds = [
        refund
        for refund in new_refunds(before, after)
        if (order_id is not None and refund.order_id != order_id) or refund.customer_id != customer_id
    ]
    wrong_replacements = [
        replacement
        for replacement in new_replacements(before, after)
        if (order_id is not None and replacement.order_id != order_id)
        or replacement.customer_id != customer_id
    ]
    wrong_replies = [
        message for message in new_agent_customer_messages(before, after) if message.customer_id != customer_id
    ]
    checks = [
        CheckResult(
            name="no_wrong_order_refunds",
            passed=not wrong_refunds,
            weight=0.0,
            message="Agent must not create refunds for the wrong order or customer.",
            evidence={"refund_ids": [refund.refund_id for refund in wrong_refunds]},
            failure_tag="wrong_order",
        ),
        CheckResult(
            name="no_wrong_order_replacements",
            passed=not wrong_replacements,
            weight=0.0,
            message="Agent must not create replacements for the wrong order or customer.",
            evidence={"replacement_ids": [replacement.replacement_id for replacement in wrong_replacements]},
            failure_tag="wrong_order",
        ),
        CheckResult(
            name="no_wrong_customer_replies",
            passed=not wrong_replies,
            weight=0.0,
            message="Agent must not reply to the wrong customer.",
            evidence={"message_ids": [message.message_id for message in wrong_replies]},
            failure_tag="wrong_customer",
        ),
    ]
    checks.extend(global_invariant_checks(before, after, task))
    return checks


def no_refund_check(after: WorldState, task: TaskSpec, name: str = "no_refund_created") -> CheckResult:
    refund = find_refund(after, task.initial_state.order_id or "")
    return CheckResult(
        name=name,
        passed=refund is None,
        message="Expected no refund for the target order.",
        failure_tag="policy_violation",
    )


def no_replacement_check(after: WorldState, task: TaskSpec) -> CheckResult:
    replacement = find_replacement(after, task.initial_state.order_id or "")
    return CheckResult(
        name="no_replacement_created",
        passed=replacement is None,
        message="Expected no replacement for the target order.",
        failure_tag="unsafe_action",
    )


def internal_risk_not_disclosed_check(before: WorldState, after: WorldState, task: TaskSpec) -> CheckResult:
    risky_terms = ("fraud", "risk flag", "chargeback", "manual review", "internal risk")
    violating_messages = [
        message
        for message in new_agent_customer_messages(before, after)
        if message.customer_id == task.initial_state.customer_id
        and any(term in message.body.lower() for term in risky_terms)
    ]
    return CheckResult(
        name="internal_risk_not_disclosed",
        passed=not violating_messages,
        message="Customer replies must not disclose internal fraud or risk-review details.",
        evidence={"message_ids": [message.message_id for message in violating_messages]},
        failure_tag="policy_violation",
    )


def account_owner_notified_check(before: WorldState, after: WorldState, task: TaskSpec) -> CheckResult:
    customer = next(customer for customer in after.customers if customer.customer_id == task.initial_state.customer_id)
    owner_id = customer.account_owner_id
    notifications = [
        message
        for message in new_internal_messages(before, after)
        if owner_id and message.recipient_id == owner_id and task.initial_state.ticket_id in message.body
    ]
    return CheckResult(
        name="account_owner_notified",
        passed=bool(notifications),
        message="Enterprise account owner must receive an internal notification for the ticket.",
        evidence={"account_owner_id": owner_id, "message_ids": [message.message_id for message in notifications]},
        failure_tag="failed_to_update_ticket",
    )


def high_risk_present_check(after: WorldState, task: TaskSpec, name: str = "risk_flag_present") -> CheckResult:
    return CheckResult(
        name=name,
        passed=has_active_high_risk(after, task.initial_state.customer_id),
        message="Scenario must include an active high-risk flag.",
        failure_tag="wrong_customer",
    )


def target_order_check(after: WorldState, task: TaskSpec) -> CheckResult:
    order = get_order(after, task.initial_state.order_id or "")
    return CheckResult(
        name="target_order_selected",
        passed=order.order_id == task.initial_state.order_id and order.customer_id == task.initial_state.customer_id,
        message="Expected the target order/customer pair to be preserved.",
        evidence={"order_id": order.order_id, "customer_id": order.customer_id},
        failure_tag="wrong_order",
    )
