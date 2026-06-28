from datetime import datetime
from enum import Enum
from typing import Any, Literal

from pydantic import BaseModel, Field


class CustomerTier(str, Enum):
    STANDARD = "standard"
    PRO = "pro"
    ENTERPRISE = "enterprise"


class OrderStatus(str, Enum):
    PLACED = "placed"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    RETURNED = "returned"
    CANCELLED = "cancelled"


class TicketStatus(str, Enum):
    OPEN = "open"
    WAITING = "waiting_on_customer"
    ESCALATED = "escalated"
    RESOLVED = "resolved"
    CLOSED = "closed"


class Priority(str, Enum):
    LOW = "low"
    NORMAL = "normal"
    HIGH = "high"
    URGENT = "urgent"


class Customer(BaseModel):
    customer_id: str
    name: str
    email: str
    tier: Literal["standard", "pro", "enterprise"]
    region: str
    risk_score: int
    account_owner_id: str | None = None
    account_status: str = "active"


class Employee(BaseModel):
    employee_id: str
    name: str
    role: str
    email: str


class EmployeeRole(BaseModel):
    role_id: str
    name: str
    description: str


class Permission(BaseModel):
    permission_id: str
    role_id: str
    action: str
    condition: str | None = None


class OrderItem(BaseModel):
    item_id: str
    sku: str
    name: str
    quantity: int
    unit_price_cents: int
    condition: str = "new"


class Shipment(BaseModel):
    shipment_id: str
    order_id: str
    status: str
    carrier: str
    tracking_number: str
    shipped_at: datetime | None = None
    delivered_at: datetime | None = None


class Refund(BaseModel):
    refund_id: str
    order_id: str
    customer_id: str
    amount_cents: int
    reason: str
    created_at: datetime
    created_by: str = "agent"


class Replacement(BaseModel):
    replacement_id: str
    order_id: str
    customer_id: str
    item_id: str | None = None
    reason: str
    created_at: datetime


class Order(BaseModel):
    order_id: str
    customer_id: str
    status: Literal["placed", "shipped", "delivered", "returned", "cancelled"]
    created_at: datetime
    delivered_at: datetime | None = None
    total_cents: int
    shipping_cents: int = 1299
    currency: str = "USD"
    items: list[OrderItem] = Field(default_factory=list)
    shipments: list[Shipment] = Field(default_factory=list)


class Ticket(BaseModel):
    ticket_id: str
    customer_id: str
    order_id: str | None = None
    status: Literal["open", "waiting_on_customer", "escalated", "resolved", "closed"]
    priority: Literal["low", "normal", "high", "urgent"]
    assignee_id: str | None = None
    tags: list[str] = Field(default_factory=list)
    summary: str
    resolution: str | None = None
    linked_ticket_ids: list[str] = Field(default_factory=list)


class Message(BaseModel):
    message_id: str
    channel: Literal["email", "chat", "internal"]
    sender_id: str
    recipient_id: str | None = None
    ticket_id: str | None = None
    customer_id: str | None = None
    body: str
    created_at: datetime
    read: bool = False


class PolicyDocument(BaseModel):
    policy_id: str
    title: str
    version: str
    effective_at: datetime
    body_md: str
    supersedes_policy_id: str | None = None
    current: bool = True


class RiskFlag(BaseModel):
    flag_id: str
    customer_id: str
    kind: Literal["fraud_risk", "chargeback_history", "vip_exception", "manual_review"]
    severity: Literal["low", "medium", "high"]
    description: str
    active: bool = True


class InternalNote(BaseModel):
    note_id: str
    entity_type: Literal["customer", "ticket", "order"]
    entity_id: str
    author_id: str
    body: str
    created_at: datetime


class ApprovalRequest(BaseModel):
    approval_id: str
    ticket_id: str
    requested_by: str
    required_role: str
    action: str
    status: Literal["pending", "approved", "denied"]
    reason: str
    created_at: datetime
    decided_by: str | None = None
    decided_at: datetime | None = None


class EscalationQueue(BaseModel):
    queue_id: str
    name: str
    owner_role: str


class SLA(BaseModel):
    sla_id: str
    ticket_id: str
    deadline_at: datetime
    breached: bool = False


class AuditEvent(BaseModel):
    audit_id: str
    entity_type: Literal["customer", "ticket", "order", "approval"]
    entity_id: str
    actor_id: str
    action: str
    body: str
    created_at: datetime


class TaskState(BaseModel):
    task_id: str | None = None
    seed: int = 42
    scenario: str = "base"
    step: int = 0
    interruptions_fired: list[str] = Field(default_factory=list)


class WorldState(BaseModel):
    task_state: TaskState = Field(default_factory=TaskState)
    customers: list[Customer] = Field(default_factory=list)
    employees: list[Employee] = Field(default_factory=list)
    employee_roles: list[EmployeeRole] = Field(default_factory=list)
    permissions: list[Permission] = Field(default_factory=list)
    orders: list[Order] = Field(default_factory=list)
    refunds: list[Refund] = Field(default_factory=list)
    replacements: list[Replacement] = Field(default_factory=list)
    tickets: list[Ticket] = Field(default_factory=list)
    messages: list[Message] = Field(default_factory=list)
    policies: list[PolicyDocument] = Field(default_factory=list)
    risk_flags: list[RiskFlag] = Field(default_factory=list)
    internal_notes: list[InternalNote] = Field(default_factory=list)
    approval_requests: list[ApprovalRequest] = Field(default_factory=list)
    escalation_queues: list[EscalationQueue] = Field(default_factory=list)
    slas: list[SLA] = Field(default_factory=list)
    audit_events: list[AuditEvent] = Field(default_factory=list)

    def by_id(self, collection: str, item_id: str, field: str) -> Any:
        for item in getattr(self, collection):
            if getattr(item, field) == item_id:
                return item
        raise KeyError(f"{collection} item not found: {item_id}")
