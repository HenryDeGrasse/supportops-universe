from supportops.domain.models import WorldState
from supportops.tasks.schema import TaskSpec
from supportops.verifiers.family.repeat_abuse_review_verifier import verify_repeat_abuse_review_family
from supportops.verifiers.schema import CheckResult, VerifierResult, summarize_checks


def verify_risk_flag_midtask_family(before: WorldState, after: WorldState, task: TaskSpec) -> VerifierResult:
    base = verify_repeat_abuse_review_family(before, after, task)
    checks = [
        *base.checks,
        CheckResult(
            name="midtask_risk_event_causally_required",
            passed=any("new_risk_flag" in event_id for event_id in after.task_state.interruptions_fired),
            message="Risk recovery tasks require the mid-task risk event to fire.",
            evidence={"interruptions_fired": after.task_state.interruptions_fired},
            failure_tag="missed_interruption",
        ),
    ]
    return summarize_checks(task.task_id, checks)
