from supportops.events.scheduler import fire_due_interruptions
from supportops.seeds.base import build_world
from supportops.tasks.loader import get_task
from supportops.tasks.schema import InterruptionSpec


class MemoryTrace:
    def __init__(self) -> None:
        self.events: list[tuple[int, str, dict]] = []

    def write(self, step: int, event_type: str, payload: dict) -> None:
        self.events.append((step, event_type, payload))


def test_step_interruption_injects_message_once() -> None:
    task = get_task("policy_update_hard_011")
    world = build_world(task.seed, task.initial_state.scenario, task.task_id)
    trace = MemoryTrace()

    assert fire_due_interruptions(world, task, 11, trace) == 0
    assert fire_due_interruptions(world, task, 12, trace) == 1
    assert fire_due_interruptions(world, task, 12, trace) == 0

    assert len(world.task_state.interruptions_fired) == 1
    assert any(message.channel == "chat" and message.customer_id == "internal" for message in world.messages)
    assert trace.events[0][1] == "interruption"
    assert trace.events[1][1] == "interruption.fired"
    assert trace.events[2][1] == "interruption.visible_in_app"


def test_after_action_interruption_fires_once() -> None:
    task = get_task("refund_easy_001").model_copy(
        update={
            "interruptions": [
                InterruptionSpec.model_validate(
                    {
                        "trigger": "after_action",
                        "after_action": "issue_refund",
                        "type": "internal_chat",
                        "from": "risk-ops",
                        "message": "Pause and check risk before continuing.",
                    }
                )
            ]
        }
    )
    world = build_world(task.seed, task.initial_state.scenario, task.task_id)
    trace = MemoryTrace()

    assert fire_due_interruptions(world, task, 2, trace, trigger="after_action", action="send_email") == 0
    assert fire_due_interruptions(world, task, 2, trace, trigger="after_action", action="issue_refund") == 1
    assert fire_due_interruptions(world, task, 2, trace, trigger="after_action", action="issue_refund") == 0

    assert len(world.task_state.interruptions_fired) == 1
    assert any("Pause and check risk" in message.body for message in world.messages)


def test_after_state_change_interruption_uses_world_predicate() -> None:
    task = get_task("refund_easy_001").model_copy(
        update={
            "interruptions": [
                InterruptionSpec.model_validate(
                    {
                        "trigger": "after_state_change",
                        "after_state_change": "ticket_closed",
                        "type": "customer_followup",
                        "from": "customer",
                        "message": "Actually, please keep the ticket open until I confirm.",
                    }
                )
            ]
        }
    )
    world = build_world(task.seed, task.initial_state.scenario, task.task_id)
    trace = MemoryTrace()

    assert fire_due_interruptions(world, task, 3, trace, trigger="after_state_change") == 0
    target_ticket = next(ticket for ticket in world.tickets if ticket.ticket_id == task.initial_state.ticket_id)
    target_ticket.status = "closed"

    assert fire_due_interruptions(world, task, 3, trace, trigger="after_state_change") == 1
    assert world.messages[-1].channel == "email"
    assert world.messages[-1].customer_id == task.initial_state.customer_id


def test_elapsed_seconds_interruption_uses_simulated_episode_time() -> None:
    task = get_task("refund_easy_001").model_copy(
        update={
            "interruptions": [
                InterruptionSpec.model_validate(
                    {
                        "trigger": "elapsed_seconds",
                        "elapsed_seconds": 5,
                        "type": "policy_update",
                        "from": "policy-ops",
                        "message": "Elapsed-time policy update for the episode.",
                    }
                )
            ]
        }
    )
    world = build_world(task.seed, task.initial_state.scenario, task.task_id)
    trace = MemoryTrace()

    assert (
        fire_due_interruptions(
            world,
            task,
            4,
            trace,
            trigger="elapsed_seconds",
            elapsed_seconds=4,
        )
        == 0
    )
    assert (
        fire_due_interruptions(
            world,
            task,
            5,
            trace,
            trigger="elapsed_seconds",
            elapsed_seconds=5,
        )
        == 1
    )
    assert (
        fire_due_interruptions(
            world,
            task,
            6,
            trace,
            trigger="elapsed_seconds",
            elapsed_seconds=6,
        )
        == 0
    )

    assert any(policy.body_md == "Elapsed-time policy update for the episode." for policy in world.policies)
