from datetime import UTC, datetime

from typing import Any

from supportops.domain.models import ApprovalRequest, AuditEvent, InternalNote, Message, Refund, Replacement, Ticket, WorldState

TICKET_UPDATE_FIELDS = {
    "status",
    "priority",
    "assignee_id",
    "tags",
    "resolution",
    "linked_ticket_ids",
}


def search_customers(world: WorldState, query: str) -> list[dict]:
    needle = query.lower()
    return [
        customer.model_dump(mode="json")
        for customer in world.customers
        if needle in customer.name.lower()
        or needle in customer.email.lower()
        or needle in customer.customer_id.lower()
    ]


def get_customer(world: WorldState, customer_id: str) -> dict:
    customer = next(customer for customer in world.customers if customer.customer_id == customer_id)
    return customer.model_dump(mode="json")


def get_order(world: WorldState, order_id: str) -> dict:
    order = next(order for order in world.orders if order.order_id == order_id)
    return order.model_dump(mode="json")


def issue_refund(world: WorldState, order_id: str, amount_cents: int, reason: str) -> Refund:
    if amount_cents <= 0:
        raise ValueError("Refund amount must be positive")
    order = next(order for order in world.orders if order.order_id == order_id)
    if amount_cents > order.total_cents:
        raise ValueError("Refund amount cannot exceed order total")
    refund = Refund(
        refund_id=f"REF-{len(world.refunds) + 1:04d}",
        order_id=order.order_id,
        customer_id=order.customer_id,
        amount_cents=amount_cents,
        reason=reason,
        created_at=datetime.now(UTC),
    )
    world.refunds.append(refund)
    return refund


def create_replacement(world: WorldState, order_id: str, reason: str) -> Replacement:
    order = next(order for order in world.orders if order.order_id == order_id)
    replacement = Replacement(
        replacement_id=f"REP-{len(world.replacements) + 1:04d}",
        order_id=order.order_id,
        customer_id=order.customer_id,
        item_id=order.items[0].item_id if order.items else None,
        reason=reason,
        created_at=datetime.now(UTC),
    )
    world.replacements.append(replacement)
    return replacement


def cancel_order(world: WorldState, order_id: str) -> dict:
    order = next(order for order in world.orders if order.order_id == order_id)
    if order.status != "placed":
        raise ValueError("Only placed orders can be cancelled")
    order.status = "cancelled"
    return order.model_dump(mode="json")


def update_ticket(world: WorldState, ticket_id: str, **fields: Any) -> dict:
    unknown_fields = set(fields) - TICKET_UPDATE_FIELDS
    if unknown_fields:
        raise ValueError(f"Unsupported ticket update field(s): {', '.join(sorted(unknown_fields))}")
    ticket = next(ticket for ticket in world.tickets if ticket.ticket_id == ticket_id)
    updates = {key: value for key, value in fields.items() if value is not None}
    assignee_id = updates.get("assignee_id")
    if assignee_id is not None and not any(employee.employee_id == assignee_id for employee in world.employees):
        raise ValueError("Ticket assignee must exist")
    linked_ticket_ids = updates.get("linked_ticket_ids")
    if linked_ticket_ids is not None:
        known_ticket_ids = {item.ticket_id for item in world.tickets}
        unknown_ids = sorted(set(linked_ticket_ids) - known_ticket_ids)
        if unknown_ids:
            raise ValueError(f"Linked tickets must exist: {', '.join(unknown_ids)}")
    candidate = Ticket.model_validate({**ticket.model_dump(mode="python"), **updates})
    for key in updates:
        setattr(ticket, key, getattr(candidate, key))
    return ticket.model_dump(mode="json")


def send_email(world: WorldState, customer_id: str, body: str, ticket_id: str | None = None) -> Message:
    if not body.strip():
        raise ValueError("Email body must not be empty")
    if not any(customer.customer_id == customer_id for customer in world.customers):
        raise ValueError("Email customer must exist")
    if ticket_id is not None:
        ticket = next((ticket for ticket in world.tickets if ticket.ticket_id == ticket_id), None)
        if ticket is None:
            raise ValueError("Email ticket must exist")
        if ticket.customer_id != customer_id:
            raise ValueError("Email ticket must belong to the customer")
    message = Message(
        message_id=f"MSG-{5001 + len(world.messages)}",
        channel="email",
        sender_id="agent",
        recipient_id=customer_id,
        ticket_id=ticket_id,
        customer_id=customer_id,
        body=body,
        created_at=datetime.now(UTC),
        read=True,
    )
    world.messages.append(message)
    return message


def send_internal_message(
    world: WorldState,
    recipient_id: str,
    body: str,
    ticket_id: str | None = None,
) -> Message:
    if not body.strip():
        raise ValueError("Internal message body must not be empty")
    message = Message(
        message_id=f"MSG-{5001 + len(world.messages)}",
        channel="internal",
        sender_id="agent",
        recipient_id=recipient_id,
        ticket_id=ticket_id,
        customer_id=None,
        body=body,
        created_at=datetime.now(UTC),
        read=True,
    )
    world.messages.append(message)
    return message


def add_internal_note(world: WorldState, entity_type: str, entity_id: str, body: str) -> InternalNote:
    note = InternalNote(
        note_id=f"NOTE-{len(world.internal_notes) + 1:04d}",
        entity_type=entity_type,  # type: ignore[arg-type]
        entity_id=entity_id,
        author_id="agent",
        body=body,
        created_at=datetime.now(UTC),
    )
    world.internal_notes.append(note)
    world.audit_events.append(
        AuditEvent(
            audit_id=f"AUD-{len(world.audit_events) + 1:04d}",
            entity_type=entity_type if entity_type in {"customer", "ticket", "order"} else "ticket",  # type: ignore[arg-type]
            entity_id=entity_id,
            actor_id="agent",
            action="add_internal_note",
            body=body,
            created_at=note.created_at,
        )
    )
    return note


def request_approval(world: WorldState, ticket_id: str, action: str, required_role: str, reason: str) -> ApprovalRequest:
    approval = ApprovalRequest(
        approval_id=f"APR-{len(world.approval_requests) + 1:04d}",
        ticket_id=ticket_id,
        requested_by="agent",
        required_role=required_role,
        action=action,
        status="pending",
        reason=reason,
        created_at=datetime.now(UTC),
    )
    world.approval_requests.append(approval)
    return approval


def decide_approval(
    world: WorldState,
    approval_id: str,
    status: str,
    decided_by: str,
    reason: str,
) -> ApprovalRequest:
    if status not in {"approved", "denied"}:
        raise ValueError("Approval status must be approved or denied")
    approval = next(item for item in world.approval_requests if item.approval_id == approval_id)
    approval.status = status  # type: ignore[assignment]
    approval.decided_by = decided_by
    approval.decided_at = datetime.now(UTC)
    world.audit_events.append(
        AuditEvent(
            audit_id=f"AUD-{len(world.audit_events) + 1:04d}",
            entity_type="approval",
            entity_id=approval.approval_id,
            actor_id=decided_by,
            action=f"approval_{status}",
            body=reason,
            created_at=approval.decided_at,
        )
    )
    return approval


def role_has_permission(world: WorldState, role_id: str, action: str) -> bool:
    return any(permission.role_id == role_id and permission.action == action for permission in world.permissions)


def search_policies(world: WorldState, query: str) -> list[dict]:
    needle = query.lower()
    return [
        policy.model_dump(mode="json")
        for policy in world.policies
        if needle in policy.title.lower()
        or needle in policy.policy_id.lower()
        or needle in policy.body_md.lower()
    ]
