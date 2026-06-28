from datetime import UTC, datetime
from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from supportops.api.deps import get_world, persist_world
from supportops.domain.models import InternalNote

router = APIRouter()


class NoteIn(BaseModel):
    body: str = Field(min_length=1)
    author_id: str = "agent"


class CustomerPatch(BaseModel):
    account_status: Literal["active", "watchlist", "restricted", "suspended"] | None = None


@router.get("")
def list_customers(q: str | None = None) -> list[dict]:
    world = get_world()
    customers = world.customers
    if q:
        needle = q.lower()
        customers = [c for c in customers if needle in c.name.lower() or needle in c.email.lower() or needle in c.customer_id.lower()]
    return [c.model_dump(mode="json") for c in customers]


@router.get("/{customer_id}")
def get_customer(customer_id: str) -> dict:
    world = get_world()
    customer = next((c for c in world.customers if c.customer_id == customer_id), None)
    if not customer:
        raise HTTPException(404, "Customer not found")
    return {
        "customer": customer.model_dump(mode="json"),
        "orders": [o.model_dump(mode="json") for o in world.orders if o.customer_id == customer_id],
        "tickets": [t.model_dump(mode="json") for t in world.tickets if t.customer_id == customer_id],
        "risk_flags": [f.model_dump(mode="json") for f in world.risk_flags if f.customer_id == customer_id and f.active],
        "notes": [n.model_dump(mode="json") for n in world.internal_notes if n.entity_type == "customer" and n.entity_id == customer_id],
    }


@router.patch("/{customer_id}")
def update_customer(customer_id: str, payload: CustomerPatch) -> dict:
    world = get_world()
    customer = next((c for c in world.customers if c.customer_id == customer_id), None)
    if not customer:
        raise HTTPException(404, "Customer not found")
    if payload.account_status is not None:
        customer.account_status = payload.account_status
    persist_world(world)
    return customer.model_dump(mode="json")


@router.post("/{customer_id}/notes")
def add_customer_note(customer_id: str, payload: NoteIn) -> dict:
    world = get_world()
    if not any(c.customer_id == customer_id for c in world.customers):
        raise HTTPException(404, "Customer not found")
    note = InternalNote(
        note_id=f"NOTE-{len(world.internal_notes) + 1:04d}",
        entity_type="customer",
        entity_id=customer_id,
        author_id=payload.author_id,
        body=payload.body,
        created_at=datetime.now(UTC),
    )
    world.internal_notes.append(note)
    persist_world(world)
    return note.model_dump(mode="json")
