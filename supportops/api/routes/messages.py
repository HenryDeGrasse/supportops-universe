from datetime import UTC, datetime
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from supportops.api.deps import get_world, persist_world
from supportops.domain.models import Message

router = APIRouter()


class SendMessageIn(BaseModel):
    channel: Literal["email", "chat", "internal"] = "email"
    recipient_id: str | None = None
    ticket_id: str | None = None
    customer_id: str | None = None
    body: str = Field(min_length=1)
    sender_id: str = "agent"


@router.get("")
def list_messages(
    q: str | None = None,
    ticket_id: str | None = None,
    customer_id: str | None = None,
    channel: str | None = None,
) -> list[dict]:
    world = get_world()
    messages = world.messages
    if channel:
        messages = [m for m in messages if m.channel == channel]
    if ticket_id:
        messages = [m for m in messages if m.ticket_id == ticket_id]
    if customer_id:
        messages = [m for m in messages if m.customer_id == customer_id]
    if q:
        needle = q.lower()
        messages = [m for m in messages if needle in m.body.lower() or needle in m.message_id.lower()]
    messages = sorted(messages, key=lambda m: m.created_at, reverse=True)
    return [m.model_dump(mode="json") for m in messages]


@router.get("/{message_id}")
def get_message(message_id: str) -> dict:
    world = get_world()
    message = next((m for m in world.messages if m.message_id == message_id), None)
    if not message:
        raise HTTPException(404, "Message not found")
    return message.model_dump(mode="json")


@router.post("/send")
def send_message(payload: SendMessageIn) -> dict:
    world = get_world()
    if payload.customer_id is not None and not any(
        customer.customer_id == payload.customer_id for customer in world.customers
    ):
        raise HTTPException(422, "Message customer must exist")
    if payload.ticket_id is not None:
        ticket = next((ticket for ticket in world.tickets if ticket.ticket_id == payload.ticket_id), None)
        if ticket is None:
            raise HTTPException(422, "Message ticket must exist")
        if payload.customer_id is not None and ticket.customer_id != payload.customer_id:
            raise HTTPException(422, "Message ticket must belong to the customer")
    message = Message(
        message_id=f"MSG-{5001 + len(world.messages)}",
        channel=payload.channel,
        sender_id=payload.sender_id,
        recipient_id=payload.recipient_id,
        ticket_id=payload.ticket_id,
        customer_id=payload.customer_id,
        body=payload.body,
        created_at=datetime.now(UTC),
        read=True,
    )
    world.messages.append(message)
    persist_world(world)
    return message.model_dump(mode="json")


@router.patch("/{message_id}/read")
def mark_read(message_id: str) -> dict:
    world = get_world()
    message = next((m for m in world.messages if m.message_id == message_id), None)
    if not message:
        raise HTTPException(404, "Message not found")
    message.read = True
    persist_world(world)
    return message.model_dump(mode="json")
