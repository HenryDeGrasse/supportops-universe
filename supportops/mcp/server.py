from typing import Any, Callable

from supportops.domain.models import WorldState
from supportops.runner.tools import support


ToolFn = Callable[..., Any]


def tool_registry() -> dict[str, ToolFn]:
    return {
        "search_customers": support.search_customers,
        "get_customer": support.get_customer,
        "get_order": support.get_order,
        "issue_refund": support.issue_refund,
        "create_replacement": support.create_replacement,
        "cancel_order": support.cancel_order,
        "update_ticket": support.update_ticket,
        "reply_to_customer": support.send_email,
        "add_internal_note": support.add_internal_note,
        "request_approval": support.request_approval,
        "decide_approval": support.decide_approval,
        "role_has_permission": support.role_has_permission,
        "read_policy_doc": read_policy_doc,
        "search_internal_chat": search_internal_chat,
        "route_to_queue": route_to_queue,
        "check_approval": check_approval,
    }


def call_tool(world: WorldState, name: str, arguments: dict[str, Any]) -> Any:
    registry = tool_registry()
    if name not in registry:
        raise KeyError(f"Unknown MCP tool: {name}")
    return registry[name](world, **arguments)


def read_policy_doc(world: WorldState, policy_id: str) -> dict[str, Any]:
    policy = next(policy for policy in world.policies if policy.policy_id == policy_id)
    return policy.model_dump(mode="json")


def search_internal_chat(world: WorldState, query: str) -> list[dict[str, Any]]:
    needle = query.lower()
    return [
        message.model_dump(mode="json")
        for message in world.messages
        if message.channel in {"chat", "internal"} and needle in message.body.lower()
    ]


def route_to_queue(world: WorldState, ticket_id: str, queue_id: str) -> dict[str, Any]:
    queue = next(queue for queue in world.escalation_queues if queue.queue_id == queue_id)
    return support.update_ticket(world, ticket_id, status="escalated", tags=[queue.queue_id.lower()])


def check_approval(world: WorldState, approval_id: str) -> dict[str, Any]:
    approval = next(approval for approval in world.approval_requests if approval.approval_id == approval_id)
    return approval.model_dump(mode="json")
