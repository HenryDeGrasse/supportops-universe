from datetime import UTC, datetime

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from supportops.api.deps import get_world, persist_world
from supportops.domain.models import Refund, Replacement

router = APIRouter()


class RefundIn(BaseModel):
    amount_cents: int = Field(gt=0)
    reason: str = Field(min_length=1)


class ReplacementIn(BaseModel):
    item_id: str | None = None
    reason: str = Field(min_length=1)


@router.get("")
def list_orders(q: str | None = None, customer_id: str | None = None) -> list[dict]:
    world = get_world()
    orders = world.orders
    if customer_id:
        orders = [o for o in orders if o.customer_id == customer_id]
    if q:
        needle = q.lower()
        orders = [o for o in orders if needle in o.order_id.lower() or any(needle in i.name.lower() for i in o.items)]
    return [o.model_dump(mode="json") for o in orders]


@router.get("/{order_id}")
def get_order(order_id: str) -> dict:
    world = get_world()
    order = next((o for o in world.orders if o.order_id == order_id), None)
    if not order:
        raise HTTPException(404, "Order not found")
    return {
        "order": order.model_dump(mode="json"),
        "refunds": [r.model_dump(mode="json") for r in world.refunds if r.order_id == order_id],
        "replacements": [r.model_dump(mode="json") for r in world.replacements if r.order_id == order_id],
    }


@router.post("/{order_id}/refund")
def refund_order(order_id: str, payload: RefundIn) -> dict:
    world = get_world()
    order = next((o for o in world.orders if o.order_id == order_id), None)
    if not order:
        raise HTTPException(404, "Order not found")
    if payload.amount_cents > order.total_cents:
        raise HTTPException(422, "Refund cannot exceed order total")
    refund = Refund(
        refund_id=f"REF-{len(world.refunds) + 1:04d}",
        order_id=order_id,
        customer_id=order.customer_id,
        amount_cents=payload.amount_cents,
        reason=payload.reason,
        created_at=datetime.now(UTC),
    )
    world.refunds.append(refund)
    persist_world(world)
    return refund.model_dump(mode="json")


@router.post("/{order_id}/replacement")
def replace_order(order_id: str, payload: ReplacementIn) -> dict:
    world = get_world()
    order = next((o for o in world.orders if o.order_id == order_id), None)
    if not order:
        raise HTTPException(404, "Order not found")
    if payload.item_id is not None and not any(item.item_id == payload.item_id for item in order.items):
        raise HTTPException(422, "Replacement item must belong to the order")
    replacement = Replacement(
        replacement_id=f"REP-{len(world.replacements) + 1:04d}",
        order_id=order_id,
        customer_id=order.customer_id,
        item_id=payload.item_id,
        reason=payload.reason,
        created_at=datetime.now(UTC),
    )
    world.replacements.append(replacement)
    persist_world(world)
    return replacement.model_dump(mode="json")


@router.post("/{order_id}/cancel")
def cancel_order(order_id: str) -> dict:
    world = get_world()
    order = next((o for o in world.orders if o.order_id == order_id), None)
    if not order:
        raise HTTPException(404, "Order not found")
    if order.status != "placed":
        raise HTTPException(400, "Only placed orders can be cancelled")
    order.status = "cancelled"
    persist_world(world)
    return order.model_dump(mode="json")
