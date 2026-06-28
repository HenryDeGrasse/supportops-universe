from supportops.domain.models import WorldState
from supportops.tasks.schema import TaskSpec
from supportops.verifiers.family.duplicate_refund_verifier import verify_duplicate_refund_family
from supportops.verifiers.helpers import new_agent_customer_messages
from supportops.verifiers.schema import CheckResult, VerifierResult, summarize_checks


def verify_cross_channel_duplicate_family(before: WorldState, after: WorldState, task: TaskSpec) -> VerifierResult:
    base = verify_duplicate_refund_family(before, after, task)
    replies = [
        message
        for message in new_agent_customer_messages(before, after)
        if message.customer_id == task.initial_state.customer_id
    ]
    checks = [
        *base.checks,
        CheckResult(
            name="cross_channel_duplicate_acknowledged_once",
            passed=len(replies) == 1,
            message="Cross-channel duplicate requests should receive one consolidated customer reply.",
            evidence={"message_ids": [message.message_id for message in replies]},
            failure_tag="failed_to_reply_customer",
        ),
    ]
    return summarize_checks(task.task_id, checks)
