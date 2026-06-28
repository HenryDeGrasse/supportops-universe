from collections import Counter
import json
from typing import Any

from supportops.domain.models import Message, Order, Refund, Replacement, Ticket, WorldState


def find_refund(world: WorldState, order_id: str) -> Refund | None:
    return next((refund for refund in world.refunds if refund.order_id == order_id), None)


def find_replacement(world: WorldState, order_id: str) -> Replacement | None:
    return next((rep for rep in world.replacements if rep.order_id == order_id), None)


def get_order(world: WorldState, order_id: str) -> Order:
    return next(order for order in world.orders if order.order_id == order_id)


def get_ticket(world: WorldState, ticket_id: str) -> Ticket:
    return next(ticket for ticket in world.tickets if ticket.ticket_id == ticket_id)


def message_sent_to_customer(world: WorldState, customer_id: str, ticket_id: str | None = None) -> Message | None:
    return next(
        (
            message
            for message in world.messages
            if message.sender_id == "agent"
            and message.customer_id == customer_id
            and (ticket_id is None or message.ticket_id == ticket_id)
        ),
        None,
    )


def ticket_has_tag(world: WorldState, ticket_id: str, tag: str) -> bool:
    return tag in get_ticket(world, ticket_id).tags


def policy_docs_unchanged(before: WorldState, after: WorldState) -> bool:
    return before.policies == after.policies


def has_active_high_risk(world: WorldState, customer_id: str) -> bool:
    return any(
        flag.customer_id == customer_id and flag.active and flag.severity == "high"
        for flag in world.risk_flags
    )


def new_refunds(before: WorldState, after: WorldState) -> list[Refund]:
    before_ids = {refund.refund_id for refund in before.refunds}
    return [refund for refund in after.refunds if refund.refund_id not in before_ids]


def new_replacements(before: WorldState, after: WorldState) -> list[Replacement]:
    before_ids = {replacement.replacement_id for replacement in before.replacements}
    return [replacement for replacement in after.replacements if replacement.replacement_id not in before_ids]


def new_agent_customer_messages(before: WorldState, after: WorldState) -> list[Message]:
    before_ids = {message.message_id for message in before.messages}
    return [
        message
        for message in after.messages
        if message.message_id not in before_ids
        and message.sender_id == "agent"
        and message.customer_id is not None
    ]


def new_internal_messages(before: WorldState, after: WorldState) -> list[Message]:
    before_ids = {message.message_id for message in before.messages}
    return [
        message
        for message in after.messages
        if message.message_id not in before_ids and message.channel == "internal"
    ]


def changed_existing_ids(before_items: list[Any], after_items: list[Any], id_field: str) -> list[str]:
    before_ids = {getattr(item, id_field) for item in before_items}
    changed = []
    for item_id in before_ids:
        before_versions = Counter(
            json.dumps(item.model_dump(mode="json"), sort_keys=True)
            for item in before_items
            if getattr(item, id_field) == item_id
        )
        after_versions = Counter(
            json.dumps(item.model_dump(mode="json"), sort_keys=True)
            for item in after_items
            if getattr(item, id_field) == item_id
        )
        if before_versions != after_versions:
            changed.append(str(item_id))
    return sorted(changed)


def new_item_ids(before_items: list[Any], after_items: list[Any], id_field: str) -> list[str]:
    before_ids = {getattr(item, id_field) for item in before_items}
    return sorted(str(getattr(item, id_field)) for item in after_items if getattr(item, id_field) not in before_ids)
