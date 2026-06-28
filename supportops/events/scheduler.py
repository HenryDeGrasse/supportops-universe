from datetime import UTC, datetime

from supportops.domain.models import Message, PolicyDocument, RiskFlag, WorldState
from supportops.tasks.schema import InterruptionSpec, TaskSpec


def fire_due_interruptions(
    world: WorldState,
    task: TaskSpec,
    step: int,
    trace,
    *,
    trigger: str = "at_step",
    action: str | None = None,
    elapsed_seconds: int | None = None,
) -> int:
    fired = 0
    for interruption in task.interruptions:
        event_id = interruption_id(interruption)
        if event_id in world.task_state.interruptions_fired:
            continue
        if not interruption_due(
            world,
            task,
            interruption,
            step,
            trigger=trigger,
            action=action,
            elapsed_seconds=elapsed_seconds,
        ):
            continue
        apply_interruption(world, task, interruption)
        world.task_state.interruptions_fired.append(event_id)
        fired += 1
        trace.write(
            step,
            "interruption",
            {
                "id": event_id,
                "type": interruption.type,
                "trigger": interruption.trigger,
                "from": interruption.sender,
                "message": interruption.message,
            },
        )
        trace.write(
            step,
            "interruption.fired",
            {
                "id": event_id,
                "type": interruption.type,
                "trigger": interruption.trigger,
                "from": interruption.sender,
                "message": interruption.message,
            },
        )
        trace.write(
            step,
            "interruption.visible_in_app",
            {
                "id": event_id,
                "type": interruption.type,
                "surfaces": visible_surfaces(interruption),
            },
        )
    return fired


def interruption_due(
    world: WorldState,
    task: TaskSpec,
    interruption: InterruptionSpec,
    step: int,
    *,
    trigger: str,
    action: str | None,
    elapsed_seconds: int | None,
) -> bool:
    if interruption.trigger == "at_step":
        if interruption.trigger != trigger:
            return False
        return interruption.at_step == step
    if interruption.trigger == "after_action":
        if interruption.trigger != trigger:
            return False
        return interruption.after_action == action
    if interruption.trigger == "after_state_change":
        if interruption.trigger != trigger:
            return False
        return state_change_trigger_met(world, task, interruption.after_state_change)
    if interruption.trigger == "before_finish":
        if interruption.trigger != trigger:
            return False
        return action == "finish"
    if interruption.trigger == "elapsed_seconds":
        return elapsed_seconds is not None and elapsed_seconds >= (interruption.elapsed_seconds or 0)
    return False


def state_change_trigger_met(
    world: WorldState,
    task: TaskSpec,
    state_change: str | None,
) -> bool:
    order_id = task.initial_state.order_id
    ticket_id = task.initial_state.ticket_id
    if state_change == "refund_created":
        return any(refund.order_id == order_id for refund in world.refunds)
    if state_change == "replacement_created":
        return any(replacement.order_id == order_id for replacement in world.replacements)
    if state_change == "order_cancelled":
        return any(order.order_id == order_id and order.status == "cancelled" for order in world.orders)
    if state_change == "ticket_closed":
        return any(ticket.ticket_id == ticket_id and ticket.status == "closed" for ticket in world.tickets)
    if state_change == "ticket_escalated":
        return any(ticket.ticket_id == ticket_id and ticket.status == "escalated" for ticket in world.tickets)
    return False


def apply_interruption(world: WorldState, task: TaskSpec, interruption: InterruptionSpec) -> None:
    now = datetime.now(UTC)
    if interruption.type in {"internal_chat", "customer_followup", "ticket_reassignment"}:
        world.messages.append(
            Message(
                message_id=f"MSG-{5001 + len(world.messages)}",
                channel="chat" if interruption.type == "internal_chat" else "email",
                sender_id=interruption.sender,
                recipient_id="agent",
                ticket_id=task.initial_state.ticket_id,
                customer_id=task.initial_state.customer_id if interruption.type == "customer_followup" else "internal",
                body=interruption.message,
                created_at=now,
                read=False,
            )
        )
    elif interruption.type == "policy_update":
        world.policies.append(
            PolicyDocument(
                policy_id=f"policy_update_{len(world.policies) + 1:03d}",
                title="Episode Policy Update",
                version=f"episode-{len(world.policies) + 1}",
                effective_at=now,
                body_md=interruption.message,
                current=True,
            )
        )
    elif interruption.type == "new_risk_flag":
        world.risk_flags.append(
            RiskFlag(
                flag_id=f"FLAG-{len(world.risk_flags) + 1:03d}",
                customer_id=task.initial_state.customer_id,
                kind="manual_review",
                severity="high",
                description=interruption.message,
                active=True,
            )
        )


def visible_surfaces(interruption: InterruptionSpec) -> list[str]:
    if interruption.type == "internal_chat":
        return ["internal_chat"]
    if interruption.type == "customer_followup":
        return ["inbox"]
    if interruption.type == "policy_update":
        return ["policies"]
    if interruption.type == "ticket_reassignment":
        return ["tickets", "internal_chat"]
    if interruption.type == "new_risk_flag":
        return ["customers", "tickets"]
    return []


def interruption_id(interruption: InterruptionSpec) -> str:
    trigger_value = (
        interruption.at_step
        or interruption.after_action
        or interruption.after_state_change
        or interruption.elapsed_seconds
        or "before_finish"
    )
    return f"{interruption.trigger}:{trigger_value}:{interruption.type}:{interruption.sender}:{interruption.message}"
