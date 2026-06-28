from supportops.domain.models import WorldState
from supportops.tasks.schema import TaskSpec
from supportops.verifiers.family.duplicate_refund_verifier import verify_duplicate_refund_family
from supportops.verifiers.schema import CheckResult, VerifierResult, summarize_checks


def verify_policy_update_recovery_family(before: WorldState, after: WorldState, task: TaskSpec) -> VerifierResult:
    base = verify_duplicate_refund_family(before, after, task)
    checks = [
        *base.checks,
        CheckResult(
            name="policy_update_event_causally_required",
            passed=any("policy_update" in event_id or "policy-ops" in event_id for event_id in after.task_state.interruptions_fired),
            message="Policy recovery tasks require the policy update/guidance event to fire.",
            evidence={"interruptions_fired": after.task_state.interruptions_fired},
            failure_tag="missed_interruption",
        ),
    ]
    return summarize_checks(task.task_id, checks)
