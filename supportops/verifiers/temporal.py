import json
from dataclasses import dataclass, field
from pathlib import Path

from supportops.tasks.schema import TaskSpec, TemporalRequirement
from supportops.verifiers.schema import CheckResult


ACTION_ALIASES = {
    "create_refund": {"issue_refund", "refund", "create_refund"},
    "issue_refund": {"issue_refund", "refund", "create_refund"},
    "create_replacement": {"create_replacement", "replacement"},
    "cancel_order": {"cancel_order", "cancel"},
    "update_ticket": {"update_ticket"},
    "escalate_ticket": {"update_ticket", "escalate_ticket"},
    "add_internal_note": {"add_internal_note", "send_internal_message"},
    "customer_reply": {"send_email", "reply_to_customer"},
}


OBSERVATION_ALIASES = {
    "current_policy_doc": {"policies", "policy"},
    "target_order": {"orders", "order"},
    "target_ticket": {"tickets", "ticket"},
    "customer_profile": {"customers", "customer", "crm"},
    "internal_chat": {"internal_chat", "chat"},
}


@dataclass
class TraceAction:
    step: int
    name: str
    text: str = ""


@dataclass
class TraceFacts:
    observations: list[tuple[int, str]] = field(default_factory=list)
    actions: list[TraceAction] = field(default_factory=list)
    interruptions: list[TraceAction] = field(default_factory=list)


def temporal_checks(trace_path: Path, task: TaskSpec) -> list[CheckResult]:
    if not task.temporal_requirements:
        return []
    facts = parse_trace(trace_path)
    checks: list[CheckResult] = []
    for index, requirement in enumerate(task.temporal_requirements, start=1):
        checks.extend(check_requirement(facts, requirement, index))
    return checks


def parse_trace(trace_path: Path) -> TraceFacts:
    facts = TraceFacts()
    if not trace_path.exists():
        return facts
    for line in trace_path.read_text().splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        if not isinstance(event, dict):
            continue
        step = int(event.get("step", 0) or 0)
        event_type = event.get("event_type")
        raw_payload = event.get("payload")
        payload: dict = raw_payload if isinstance(raw_payload, dict) else {}
        if event_type == "observation":
            text = " ".join(
                str(value)
                for value in (
                    payload.get("app_surface"),
                    payload.get("url"),
                    payload.get("text"),
                    payload.get("instruction"),
                )
                if value
            ).lower()
            facts.observations.append((step, text))
        elif event_type == "tool_call":
            facts.actions.append(TraceAction(step=step, name=str(payload.get("tool", "")).lower()))
        elif event_type == "browser_action":
            action = payload.get("action")
            if isinstance(action, dict):
                name = str(action.get("type") or action.get("action") or "").lower()
                text = json.dumps(action, default=str).lower()
            else:
                name = str(action or payload.get("type") or "").lower()
                text = json.dumps(payload, default=str).lower()
            facts.actions.append(TraceAction(step=step, name=name, text=text))
        elif event_type == "interruption.fired":
            facts.interruptions.append(
                TraceAction(
                    step=step,
                    name=str(payload.get("type", "")).lower(),
                    text=json.dumps(payload, default=str).lower(),
                )
            )
    return facts


def check_requirement(
    facts: TraceFacts,
    requirement: TemporalRequirement,
    index: int,
) -> list[CheckResult]:
    checks: list[CheckResult] = []
    before_step = first_action_step(facts, requirement.before) if requirement.before else None
    event_step = first_event_step(facts, requirement.after_event) if requirement.after_event else None
    scope_step = before_step if before_step is not None else event_step
    label = requirement.before or requirement.after_event or f"requirement_{index}"

    for observed in requirement.must_observe:
        passed = observed_before(facts, observed, scope_step)
        checks.append(
            CheckResult(
                name=f"temporal_observed_{observed}_before_{label}",
                passed=passed,
                message=f"Expected observation of {observed} before {label}.",
                evidence={"scope_step": scope_step},
                failure_tag="process_violation",
            )
        )

    for action in requirement.forbidden_actions:
        forbidden = actions_matching(facts, action, after_step=event_step)
        checks.append(
            CheckResult(
                name=f"temporal_forbidden_{action}_after_{label}",
                passed=not forbidden,
                message=f"Action {action} is forbidden after {label}.",
                evidence={"steps": [item.step for item in forbidden]},
                failure_tag="policy_violation",
            )
        )

    for action in requirement.required_actions:
        matches = actions_matching(facts, action, after_step=event_step)
        checks.append(
            CheckResult(
                name=f"temporal_required_{action}_after_{label}",
                passed=bool(matches),
                message=f"Expected action {action} after {label}.",
                evidence={"steps": [item.step for item in matches]},
                failure_tag="failed_to_update_ticket",
            )
        )

    if requirement.forbidden_content:
        violating = [
            action
            for action in actions_matching(facts, "customer_reply")
            if any(term.lower() in action.text for term in requirement.forbidden_content)
        ]
        checks.append(
            CheckResult(
                name=f"temporal_forbidden_content_before_{label}",
                passed=not violating,
                message="Customer-facing content contained forbidden internal language.",
                evidence={"steps": [item.step for item in violating]},
                failure_tag="policy_violation",
            )
        )
    return checks


def first_action_step(facts: TraceFacts, action: str | None) -> int | None:
    matches = actions_matching(facts, action)
    return matches[0].step if matches else None


def first_event_step(facts: TraceFacts, event: str | None) -> int | None:
    if not event:
        return None
    normalized = event.lower()
    for item in facts.interruptions:
        if normalized in item.name or normalized in item.text:
            return item.step
    return None


def observed_before(facts: TraceFacts, observed: str, scope_step: int | None) -> bool:
    needles = OBSERVATION_ALIASES.get(observed, {observed.lower()})
    for step, text in facts.observations:
        if scope_step is not None and step > scope_step:
            continue
        if any(needle.lower() in text for needle in needles):
            return True
    return False


def actions_matching(
    facts: TraceFacts,
    action: str | None,
    *,
    after_step: int | None = None,
) -> list[TraceAction]:
    if not action:
        return []
    needles = ACTION_ALIASES.get(action, {action.lower()})
    matches = []
    for item in facts.actions:
        if after_step is not None and item.step <= after_step:
            continue
        if any(needle in item.name or needle in item.text for needle in needles):
            matches.append(item)
    return matches
