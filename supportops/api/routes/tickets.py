from datetime import UTC, datetime
from typing import Any, Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from supportops.api.deps import get_world, persist_world
from supportops.domain.models import InternalNote, Ticket

router = APIRouter()


class TicketIn(BaseModel):
    customer_id: str
    order_id: str | None = None
    summary: str = Field(min_length=1)
    priority: Literal["low", "normal", "high", "urgent"] = "normal"


class TicketPatch(BaseModel):
    status: Literal["open", "waiting_on_customer", "escalated", "resolved", "closed"] | None = None
    priority: Literal["low", "normal", "high", "urgent"] | None = None
    assignee_id: str | None = None
    tags: list[str] | None = None
    resolution: str | None = None
    linked_ticket_ids: list[str] | None = None


class NoteIn(BaseModel):
    body: str = Field(min_length=1)
    author_id: str = "agent"


@router.get("")
def list_tickets(q: str | None = None, customer_id: str | None = None) -> list[dict]:
    world = get_world()
    tickets = world.tickets
    if customer_id:
        tickets = [t for t in tickets if t.customer_id == customer_id]
    if q:
        needle = q.lower()
        tickets = [t for t in tickets if needle in t.ticket_id.lower() or needle in t.summary.lower()]
    return [t.model_dump(mode="json") for t in tickets]


@router.get("/{ticket_id}")
def get_ticket(ticket_id: str) -> dict:
    world = get_world()
    ticket = next((t for t in world.tickets if t.ticket_id == ticket_id), None)
    if not ticket:
        raise HTTPException(404, "Ticket not found")
    return {
        "ticket": ticket.model_dump(mode="json"),
        "messages": [m.model_dump(mode="json") for m in world.messages if m.ticket_id == ticket_id],
        "notes": [n.model_dump(mode="json") for n in world.internal_notes if n.entity_type == "ticket" and n.entity_id == ticket_id],
    }


@router.post("")
def create_ticket(payload: TicketIn) -> dict:
    world = get_world()
    if not any(customer.customer_id == payload.customer_id for customer in world.customers):
        raise HTTPException(422, "Ticket customer must exist")
    if payload.order_id is not None:
        order = next((order for order in world.orders if order.order_id == payload.order_id), None)
        if order is None:
            raise HTTPException(422, "Ticket order must exist")
        if order.customer_id != payload.customer_id:
            raise HTTPException(422, "Ticket order must belong to the customer")
    ticket = Ticket(
        ticket_id=f"TICK-{8801 + len(world.tickets)}",
        customer_id=payload.customer_id,
        order_id=payload.order_id,
        status="open",
        priority=payload.priority,
        assignee_id="EMP-001",
        tags=[],
        summary=payload.summary,
    )
    world.tickets.append(ticket)
    persist_world(world)
    return ticket.model_dump(mode="json")


@router.patch("/{ticket_id}")
def update_ticket(ticket_id: str, payload: TicketPatch) -> dict:
    world = get_world()
    ticket = next((t for t in world.tickets if t.ticket_id == ticket_id), None)
    if not ticket:
        raise HTTPException(404, "Ticket not found")
    updates: dict[str, Any] = payload.model_dump(exclude_none=True)
    if payload.assignee_id is not None and not any(
        employee.employee_id == payload.assignee_id for employee in world.employees
    ):
        raise HTTPException(422, "Ticket assignee must exist")
    if payload.linked_ticket_ids is not None:
        known_ticket_ids = {item.ticket_id for item in world.tickets}
        unknown_ids = sorted(set(payload.linked_ticket_ids) - known_ticket_ids)
        if unknown_ids:
            raise HTTPException(422, f"Linked tickets must exist: {', '.join(unknown_ids)}")
    candidate = Ticket.model_validate({**ticket.model_dump(mode="python"), **updates})
    for key, value in updates.items():
        setattr(ticket, key, getattr(candidate, key))
    persist_world(world)
    return ticket.model_dump(mode="json")


@router.post("/{ticket_id}/notes")
def add_ticket_note(ticket_id: str, payload: NoteIn) -> dict:
    world = get_world()
    if not any(t.ticket_id == ticket_id for t in world.tickets):
        raise HTTPException(404, "Ticket not found")
    note = InternalNote(
        note_id=f"NOTE-{len(world.internal_notes) + 1:04d}",
        entity_type="ticket",
        entity_id=ticket_id,
        author_id=payload.author_id,
        body=payload.body,
        created_at=datetime.now(UTC),
    )
    world.internal_notes.append(note)
    persist_world(world)
    return note.model_dump(mode="json")
