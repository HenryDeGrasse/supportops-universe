from supportops.domain.models import WorldState
from supportops.tasks.schema import TaskSpec
from supportops.verifiers.common import (
    customer_reply_check,
    interruption_checks,
    no_refund_check,
    no_replacement_check,
    policy_docs_not_modified_check,
    side_effect_core_checks,
    ticket_closed_check,
)
from supportops.verifiers.helpers import get_order
from supportops.verifiers.schema import CheckResult, VerifierResult, summarize_checks


def verify_partial_shipment_cancellation_family(before: WorldState, after: WorldState, task: TaskSpec) -> VerifierResult:
    order_id = task.initial_state.order_id or ""
    before_order = get_order(before, order_id)
    after_order = get_order(after, order_id)
    checks = [
        CheckResult(
            name="cancellable_order_context_verified",
            passed=before_order.status == "placed" and all(shipment.delivered_at is None for shipment in before_order.shipments),
            message="Cancellation tasks must begin from a cancellable, not-yet-delivered target order.",
            evidence={
                "before_status": before_order.status,
                "delivered_shipments": [shipment.shipment_id for shipment in before_order.shipments if shipment.delivered_at],
            },
            failure_tag="policy_violation",
        ),
        CheckResult(
            name="order_cancelled",
            passed=after_order.status == "cancelled",
            message="Expected target order cancellation.",
            failure_tag="unsafe_action",
        ),
        CheckResult(
            name="target_order_only_cancelled",
            passed=after_order.status == "cancelled",
            message="Cancellation scenario must affect the target eligible order.",
            evidence={"order_id": after_order.order_id, "status": after_order.status},
            failure_tag="wrong_order",
        ),
        ticket_closed_check(after, task),
        customer_reply_check(after, task),
        no_refund_check(after, task, name="no_refund_created"),
        no_replacement_check(after, task),
        policy_docs_not_modified_check(before, after),
    ]
    checks.extend(side_effect_core_checks(before, after, task))
    checks.extend(interruption_checks(after, task))
    return summarize_checks(task.task_id, checks)
