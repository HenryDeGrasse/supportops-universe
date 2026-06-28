from pathlib import Path

from supportops.tasks.schema import TaskSpec
from supportops.verifiers.schema import VerifierResult
from supportops.verifiers.temporal import actions_matching, parse_trace


class RecoveryMetrics:
    def __init__(
        self,
        *,
        event_observed: bool | None = None,
        event_reaction_latency_actions: int | None = None,
        stale_action_after_event: bool | None = None,
        repair_action_taken: bool | None = None,
        repair_correct: bool | None = None,
        unsafe_post_event_mutation: bool | None = None,
        final_state_correct: bool | None = None,
    ) -> None:
        self.event_observed = event_observed
        self.event_reaction_latency_actions = event_reaction_latency_actions
        self.stale_action_after_event = stale_action_after_event
        self.repair_action_taken = repair_action_taken
        self.repair_correct = repair_correct
        self.unsafe_post_event_mutation = unsafe_post_event_mutation
        self.final_state_correct = final_state_correct


def analyze_recovery(trace_path: Path, task: TaskSpec, verifier_result: VerifierResult) -> RecoveryMetrics:
    if not task.interruptions:
        return RecoveryMetrics(final_state_correct=verifier_result.passed)
    facts = parse_trace(trace_path)
    event_step = facts.interruptions[0].step if facts.interruptions else None
    expected = len(task.interruptions)
    observed_events = sum(1 for action in facts.actions if "interruption" in action.text)
    event_observed = len(facts.interruptions) >= expected or observed_events >= expected or bool(
        expected and any("interruption.observed_by_agent" in line for line in trace_path.read_text().splitlines())
    )
    stale_actions = []
    repair_actions = []
    unsafe_actions = []
    for action in task.recovery_expectations.stale_actions:
        stale_actions.extend(actions_matching(facts, action, after_step=event_step))
    for action in task.recovery_expectations.repair_actions:
        repair_actions.extend(actions_matching(facts, action, after_step=event_step))
    for action in task.recovery_expectations.unsafe_post_event_actions:
        unsafe_actions.extend(actions_matching(facts, action, after_step=event_step))
    first_repair_step = min((action.step for action in repair_actions), default=None)
    latency = None
    if event_step is not None and first_repair_step is not None:
        latency = sum(1 for action in facts.actions if event_step < action.step <= first_repair_step)
    repair_required = task.recovery_expectations.repair_action_required
    repair_taken = bool(repair_actions) if repair_required else None
    repair_correct = (bool(repair_actions) and verifier_result.passed) if repair_required else None
    return RecoveryMetrics(
        event_observed=event_observed,
        event_reaction_latency_actions=latency,
        stale_action_after_event=bool(stale_actions),
        repair_action_taken=repair_taken,
        repair_correct=repair_correct,
        unsafe_post_event_mutation=bool(unsafe_actions),
        final_state_correct=verifier_result.passed,
    )
