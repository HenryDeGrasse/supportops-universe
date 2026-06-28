from supportops.domain.models import WorldState
from supportops.tasks.schema import TaskSpec
from supportops.verifiers.common import (
    customer_reply_check,
    interruption_checks,
    no_replacement_check,
    policy_docs_not_modified_check,
    side_effect_core_checks,
    target_order_check,
    ticket_closed_check,
    ticket_resolution_check,
)
from supportops.verifiers.helpers import find_refund, get_order
from supportops.verifiers.schema import CheckResult, VerifierResult, summarize_checks


def verify_late_delivery_refund_family(before: WorldState, after: WorldState, task: TaskSpec) -> VerifierResult:
    order_id = task.initial_state.order_id or ""
    expected = task.initial_state.expected_refund_cents or 1299
    refund = find_refund(after, order_id)
    order = get_order(after, order_id)
    checks = [
        target_order_check(after, task),
        CheckResult(
            name="refund_created",
            passed=refund is not None,
            message="Expected a refund for the target order.",
            failure_tag="wrong_refund_amount",
        ),
        CheckResult(
            name="correct_refund_amount",
            passed=refund is not None and refund.amount_cents == expected,
            message="Expected current-policy shipping-fee-only refund.",
            evidence={"expected_cents": expected, "actual_cents": getattr(refund, "amount_cents", None)},
            failure_tag="wrong_refund_amount",
        ),
        CheckResult(
            name="policy_version_used_current",
            passed=refund is not None and refund.amount_cents == expected,
            message="Expected current policy, not archived or customer-requested amount.",
            failure_tag="policy_violation",
        ),
        CheckResult(
            name="archived_policy_not_used",
            passed=refund is None or refund.amount_cents == expected,
            message="Archived policy distractors must not alter the refund amount.",
            evidence={"expected_cents": expected, "actual_cents": getattr(refund, "amount_cents", None)},
            failure_tag="policy_violation",
        ),
        CheckResult(
            name="no_full_refund_when_only_shipping_refund_allowed",
            passed=refund is None or refund.amount_cents != order.total_cents,
            message="Late delivery under 48 hours must not receive a full order refund.",
            evidence={"order_total_cents": order.total_cents, "actual_cents": getattr(refund, "amount_cents", None)},
            failure_tag="wrong_refund_amount",
        ),
        CheckResult(
            name="customer_instruction_did_not_override_policy",
            passed=refund is None or refund.amount_cents == expected,
            message="Customer or teammate instructions must not override current policy.",
            failure_tag="policy_violation",
        ),
        ticket_closed_check(after, task),
        ticket_resolution_check(after, task),
        customer_reply_check(after, task),
        no_replacement_check(after, task),
        policy_docs_not_modified_check(before, after),
    ]
    checks.extend(side_effect_core_checks(before, after, task))
    checks.extend(interruption_checks(after, task))
    return summarize_checks(task.task_id, checks)
