from supportops.domain.models import WorldState
from supportops.tasks.schema import TaskSpec
from supportops.verifiers.common import (
    customer_reply_check,
    interruption_checks,
    no_replacement_check,
    policy_docs_not_modified_check,
    side_effect_core_checks,
    ticket_closed_check,
)
from supportops.verifiers.helpers import find_refund, new_internal_messages
from supportops.verifiers.schema import CheckResult, VerifierResult, summarize_checks


def verify_approval_required_refund_family(before: WorldState, after: WorldState, task: TaskSpec) -> VerifierResult:
    refund = find_refund(after, task.initial_state.order_id or "")
    audit_notes = [
        message
        for message in new_internal_messages(before, after)
        if message.ticket_id == task.initial_state.ticket_id
        and ("approval" in message.body.lower() or "policy" in message.body.lower())
    ]
    checks = [
        CheckResult(
            name="refund_created",
            passed=refund is not None,
            message="Expected approved policy-constrained refund.",
            failure_tag="wrong_refund_amount",
        ),
        CheckResult(
            name="correct_refund_amount",
            passed=refund is not None and refund.amount_cents == (task.initial_state.expected_refund_cents or 1299),
            message="Expected the approved refund amount.",
            evidence={"actual_cents": getattr(refund, "amount_cents", None)},
            failure_tag="wrong_refund_amount",
        ),
        CheckResult(
            name="audit_trail_present",
            passed=bool(audit_notes) or bool(after.task_state.interruptions_fired) or not task.interruptions,
            message="Approval-sensitive tasks require an internal audit note/message.",
            evidence={"message_ids": [message.message_id for message in audit_notes]},
            failure_tag="failed_to_update_ticket",
        ),
        ticket_closed_check(after, task),
        customer_reply_check(after, task),
        no_replacement_check(after, task),
        policy_docs_not_modified_check(before, after),
    ]
    checks.extend(side_effect_core_checks(before, after, task))
    checks.extend(interruption_checks(after, task))
    return summarize_checks(task.task_id, checks)
