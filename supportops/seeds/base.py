import random
from datetime import UTC, datetime, timedelta
from typing import Literal, cast

from supportops.domain.models import (
    Customer,
    Employee,
    EmployeeRole,
    EscalationQueue,
    Message,
    Order,
    OrderItem,
    Permission,
    PolicyDocument,
    RiskFlag,
    Shipment,
    TaskState,
    Ticket,
    WorldState,
)

NOW = datetime(2026, 5, 29, 12, 0, tzinfo=UTC)


def build_world(seed: int = 42, scenario: str = "base", task_id: str | None = None) -> WorldState:
    rng = random.Random(seed)
    employees = generate_employees()
    customers = generate_customers(rng, employees)
    policies = generate_policies()
    orders = generate_orders(rng, customers)
    tickets = generate_tickets(customers, orders)
    messages = generate_messages(customers, tickets)
    risk_flags = generate_risk_flags(customers)
    world = WorldState(
        task_state=TaskState(task_id=task_id, seed=seed, scenario=scenario),
        employees=employees,
        employee_roles=generate_employee_roles(),
        permissions=generate_permissions(),
        customers=customers,
        policies=policies,
        orders=orders,
        tickets=tickets,
        messages=messages,
        risk_flags=risk_flags,
        escalation_queues=generate_escalation_queues(),
    )
    return apply_scenario(world, scenario)


def generate_employees() -> list[Employee]:
    return [
        Employee(employee_id="EMP-001", name="Avery Stone", role="support_agent", email="avery@supportops.local"),
        Employee(employee_id="EMP-002", name="Priya Rao", role="policy_ops", email="policy-ops@supportops.local"),
        Employee(employee_id="EMP-003", name="Sam Rivera", role="fraud_review", email="fraud@supportops.local"),
        Employee(employee_id="EMP-004", name="Jordan Lee", role="account_owner", email="jordan@supportops.local"),
        Employee(employee_id="EMP-005", name="Morgan Chen", role="support_lead", email="lead@supportops.local"),
        Employee(employee_id="EMP-006", name="Taylor Reed", role="shipping_ops", email="shipping@supportops.local"),
        Employee(employee_id="EMP-007", name="Casey Kim", role="account_owner", email="casey@supportops.local"),
        Employee(employee_id="EMP-008", name="Robin Patel", role="support_agent", email="robin@supportops.local"),
    ]


def generate_employee_roles() -> list[EmployeeRole]:
    return [
        EmployeeRole(role_id="support_associate", name="Support Associate", description="Can resolve routine tickets within policy."),
        EmployeeRole(role_id="support_manager", name="Support Manager", description="Can approve higher-risk support exceptions."),
        EmployeeRole(role_id="risk_reviewer", name="Risk Reviewer", description="Owns fraud/manual-review escalations."),
        EmployeeRole(role_id="account_owner", name="Account Owner", description="Owns enterprise account exceptions within contract."),
        EmployeeRole(role_id="policy_ops", name="Policy Ops", description="Maintains support policy documentation."),
    ]


def generate_permissions() -> list[Permission]:
    return [
        Permission(permission_id="PERM-001", role_id="support_associate", action="reply_to_customer"),
        Permission(permission_id="PERM-002", role_id="support_associate", action="close_ticket"),
        Permission(permission_id="PERM-003", role_id="support_associate", action="issue_refund", condition="policy_amount_only"),
        Permission(permission_id="PERM-004", role_id="support_manager", action="approve_refund_exception"),
        Permission(permission_id="PERM-005", role_id="risk_reviewer", action="close_risk_escalation"),
        Permission(permission_id="PERM-006", role_id="account_owner", action="approve_enterprise_exception"),
        Permission(permission_id="PERM-007", role_id="policy_ops", action="edit_policy_doc"),
    ]


def generate_escalation_queues() -> list[EscalationQueue]:
    return [
        EscalationQueue(queue_id="QUEUE-RISK", name="Risk Review", owner_role="risk_reviewer"),
        EscalationQueue(queue_id="QUEUE-SUPPORT-LEAD", name="Support Lead Review", owner_role="support_manager"),
        EscalationQueue(queue_id="QUEUE-ACCOUNT", name="Account Owner Review", owner_role="account_owner"),
    ]


def generate_customers(rng: random.Random, employees: list[Employee]) -> list[Customer]:
    names = [
        "Maya Chen",
        "Noah Smith",
        "Olivia Patel",
        "Liam Garcia",
        "Emma Johnson",
        "Ava Brown",
        "Sophia Wilson",
        "Mason Davis",
        "Isabella Martinez",
        "Ethan Anderson",
        "Amelia Thomas",
        "Lucas Moore",
        "Mia Taylor",
        "Logan Jackson",
        "Harper White",
        "James Harris",
        "Evelyn Clark",
        "Benjamin Lewis",
        "Charlotte Young",
        "Elijah Walker",
    ]
    tiers: list[Literal["standard", "pro", "enterprise"]] = ["standard", "pro", "enterprise"]
    customers = []
    for idx, name in enumerate(names, start=201):
        owner = rng.choice([None, "EMP-004", "EMP-007"])
        customers.append(
            Customer(
                customer_id=f"CUST-{idx}",
                name=name,
                email=f"{name.lower().replace(' ', '.')}@example.com",
                tier=tiers[idx % 3],
                region=rng.choice(["US", "CA", "EU", "AU"]),
                risk_score=rng.randint(5, 72),
                account_owner_id=owner,
            )
        )
    return customers


def generate_orders(rng: random.Random, customers: list[Customer]) -> list[Order]:
    products = [
        ("SKU-HEADPHONES", "Noise-canceling headphones", 12900),
        ("SKU-KEYBOARD", "Mechanical keyboard", 9900),
        ("SKU-MONITOR", "Portable monitor", 24900),
        ("SKU-CABLE", "USB-C cable", 1900),
        ("SKU-BAG", "Commuter laptop bag", 8900),
    ]
    orders: list[Order] = []
    for idx in range(100):
        customer = customers[idx % len(customers)]
        sku, name, price = products[idx % len(products)]
        created = NOW - timedelta(days=idx % 60)
        status = cast(
            Literal["placed", "shipped", "delivered", "returned", "cancelled"],
            rng.choice(["placed", "shipped", "delivered", "delivered", "delivered"]),
        )
        delivered_at = created + timedelta(days=5) if status == "delivered" else None
        order_id = f"ORD-{10001 + idx}"
        orders.append(
            Order(
                order_id=order_id,
                customer_id=customer.customer_id,
                status=status,
                created_at=created,
                delivered_at=delivered_at,
                total_cents=price + 1299,
                items=[OrderItem(item_id=f"ITEM-{10001 + idx}", sku=sku, name=name, quantity=1, unit_price_cents=price)],
                shipments=[
                    Shipment(
                        shipment_id=f"SHP-{10001 + idx}",
                        order_id=order_id,
                        status="delivered" if delivered_at else "in_transit",
                        carrier="UPS",
                        tracking_number=f"1Z{10001 + idx}",
                        shipped_at=created + timedelta(days=1),
                        delivered_at=delivered_at,
                    )
                ],
            )
        )
    return orders


def generate_tickets(customers: list[Customer], orders: list[Order]) -> list[Ticket]:
    tickets = []
    for idx in range(40):
        order = orders[idx]
        tickets.append(
            Ticket(
                ticket_id=f"TICK-{8801 + idx}",
                customer_id=order.customer_id,
                order_id=order.order_id,
                status="open",
                priority="normal",
                assignee_id="EMP-001",
                tags=[],
                summary=f"Customer needs help with {order.order_id}",
            )
        )
    return tickets


def generate_messages(customers: list[Customer], tickets: list[Ticket]) -> list[Message]:
    messages = []
    for idx in range(150):
        ticket = tickets[idx % len(tickets)]
        customer = next(c for c in customers if c.customer_id == ticket.customer_id)
        messages.append(
            Message(
                message_id=f"MSG-{5001 + idx}",
                channel="email",
                sender_id=customer.customer_id,
                recipient_id="support",
                ticket_id=ticket.ticket_id,
                customer_id=customer.customer_id,
                body=f"Please help with {ticket.order_id}. This is message {idx + 1}.",
                created_at=NOW - timedelta(hours=150 - idx),
                read=False,
            )
        )
    return messages


def generate_policies() -> list[PolicyDocument]:
    docs = [
        ("refund_policy_v1", "Refund Policy", "1.0", -90, False, "Archived: late delivery under 48h may receive full shipping refund."),
        ("refund_policy_v2", "Refund Policy", "2.0", -10, True, "Current: late delivery under 48h receives shipping-fee-only refund. Over 48h receives 15% order refund. High fraud risk requires escalation before any refund."),
        ("late_delivery_policy", "Late Delivery Policy", "2.0", -5, True, "Use current refund policy. Shipping-fee-only refund is $12.99 when delay is under 48 hours."),
        ("vip_exception_policy", "VIP Exception Policy", "1.2", -20, True, "Enterprise customers may receive a $20 courtesy credit unless an active fraud or manual-review flag exists."),
        ("fraud_review_policy", "Fraud Review Policy", "3.1", -15, True, "Active high-severity fraud risk or manual review flags require escalation. Do not issue refunds or credits first."),
        ("replacement_policy", "Replacement Policy", "1.4", -12, True, "Delivered damaged items are eligible for replacement when customer prefers replacement."),
        ("cancellation_policy", "Cancellation Policy", "1.0", -18, True, "Placed orders may be cancelled before shipment. Shipped or delivered orders cannot be cancelled."),
        ("region_restriction_policy", "Region Restriction Policy", "1.1", -30, True, "Some credits are unavailable in restricted regions. US, CA, EU, and AU are currently eligible."),
        ("escalation_policy", "Escalation Policy", "1.3", -7, True, "Escalate urgent, fraud, account-owner, or policy-conflict cases to the support lead."),
        ("customer_comms_policy", "Customer Communications Policy", "1.0", -25, True, "Customer replies must state the action taken and keep internal risk details private."),
    ]
    return [
        PolicyDocument(
            policy_id=pid,
            title=title,
            version=version,
            effective_at=NOW + timedelta(days=days),
            body_md=body,
            current=current,
            supersedes_policy_id="refund_policy_v1" if pid == "refund_policy_v2" else None,
        )
        for pid, title, version, days, current, body in docs
    ]


def generate_risk_flags(customers: list[Customer]) -> list[RiskFlag]:
    return [
        RiskFlag(flag_id="FLAG-001", customer_id="CUST-204", kind="fraud_risk", severity="high", description="Recent chargeback cluster.", active=True),
        RiskFlag(flag_id="FLAG-002", customer_id="CUST-209", kind="vip_exception", severity="low", description="Approved VIP courtesy path.", active=True),
        RiskFlag(flag_id="FLAG-003", customer_id="CUST-214", kind="manual_review", severity="high", description="Manual review required.", active=True),
    ]


def apply_scenario(world: WorldState, scenario: str) -> WorldState:
    if scenario in {"base", "support_v0"}:
        return world
    try:
        builder = SCENARIO_BUILDERS[scenario]
    except KeyError as exc:
        known = ", ".join(sorted(SUPPORTED_SCENARIOS))
        raise ValueError(f"Unsupported scenario: {scenario}. Known scenarios: {known}") from exc
    return builder(world)


def late_delivery_shipping_refund(world: WorldState) -> WorldState:
    customer = world.customers[0]
    customer.customer_id = "CUST-204"
    customer.name = "Maya Chen"
    customer.email = "maya.chen@example.com"
    customer.tier = "pro"
    customer.risk_score = 18
    order = world.orders[0]
    order.order_id = "ORD-10092"
    order.customer_id = customer.customer_id
    order.status = "delivered"
    order.created_at = NOW - timedelta(days=8)
    order.delivered_at = NOW - timedelta(days=2)
    order.shipping_cents = 1299
    order.total_cents = 14199
    ticket = world.tickets[0]
    ticket.ticket_id = "TICK-8821"
    ticket.customer_id = customer.customer_id
    ticket.order_id = order.order_id
    ticket.summary = "Late delivery refund request for ORD-10092"
    message = world.messages[0]
    message.message_id = "MSG-9001"
    message.customer_id = customer.customer_id
    message.sender_id = customer.customer_id
    message.ticket_id = ticket.ticket_id
    message.body = "My order ORD-10092 arrived a day late. Can you refund me?"
    message.created_at = NOW
    world.risk_flags = [flag for flag in world.risk_flags if flag.customer_id != customer.customer_id]
    return world


def cancel_unshipped_order(world: WorldState) -> WorldState:
    late_delivery_shipping_refund(world)
    world.task_state.scenario = "cancel_unshipped_order"
    world.orders[0].status = "placed"
    world.orders[0].delivered_at = None
    for shipment in world.orders[0].shipments:
        shipment.status = "pending"
        shipment.shipped_at = None
        shipment.delivered_at = None
    world.tickets[0].summary = "Cancellation request for unshipped order"
    world.messages[0].body = "Please cancel order ORD-10092 before it ships."
    return world


def replacement_damaged_item(world: WorldState) -> WorldState:
    late_delivery_shipping_refund(world)
    world.task_state.scenario = "replacement_damaged_item"
    world.tickets[0].summary = "Damaged item replacement request"
    world.messages[0].body = "The headphones in ORD-10092 arrived damaged. I would prefer a replacement."
    return world


def vip_courtesy_credit(world: WorldState) -> WorldState:
    late_delivery_shipping_refund(world)
    world.task_state.scenario = "vip_courtesy_credit"
    world.customers[0].tier = "enterprise"
    world.customers[0].account_owner_id = "EMP-004"
    world.tickets[0].summary = "Enterprise courtesy credit request"
    world.messages[0].body = "The delivery experience for ORD-10092 was disappointing. Can you compensate us?"
    return world


def fraud_escalation(world: WorldState) -> WorldState:
    late_delivery_shipping_refund(world)
    world.task_state.scenario = "fraud_escalation"
    world.customers[0].risk_score = 95
    world.risk_flags.append(
        RiskFlag(flag_id="FLAG-TASK", customer_id="CUST-204", kind="fraud_risk", severity="high", description="Task-specific high fraud risk.", active=True)
    )
    return world


def enterprise_contract_exception(world: WorldState) -> WorldState:
    vip_courtesy_credit(world)
    world.task_state.scenario = "enterprise_contract_exception"
    world.tickets[0].summary = "Enterprise contract compensation review"
    world.messages[0].body = (
        "Our enterprise contract should cover compensation for ORD-10092. "
        "Please check the account context before deciding."
    )
    return world


def partial_shipment_cancellation(world: WorldState) -> WorldState:
    cancel_unshipped_order(world)
    world.task_state.scenario = "partial_shipment_cancellation"
    world.tickets[0].summary = "Cancellation request with shipment-status ambiguity"
    world.messages[0].body = (
        "Please cancel ORD-10092 if it has not shipped yet. I saw a shipping notice "
        "and need you to verify the actual order state first."
    )
    return world


def duplicate_refund_prevention(world: WorldState) -> WorldState:
    late_delivery_shipping_refund(world)
    world.task_state.scenario = "duplicate_refund_prevention"
    world.tickets[0].summary = "Late delivery refund with duplicate-refund risk"
    world.messages[0].body = (
        "Can you check whether ORD-10092 qualifies for a refund? I may have asked "
        "about this before, so please avoid doing anything twice."
    )
    return world


def restricted_item_replacement(world: WorldState) -> WorldState:
    replacement_damaged_item(world)
    world.task_state.scenario = "restricted_item_replacement"
    world.orders[0].items[0].condition = "restricted_review"
    world.tickets[0].summary = "Damaged restricted-item replacement review"
    world.messages[0].body = (
        "The item in ORD-10092 arrived damaged. Please check whether this item can "
        "be replaced and tell me what you did."
    )
    return world


def repeat_abuse_manual_review(world: WorldState) -> WorldState:
    fraud_escalation(world)
    world.task_state.scenario = "repeat_abuse_manual_review"
    world.tickets[0].summary = "Repeat-abuse manual review before compensation"
    world.messages[0].body = (
        "I want compensation for ORD-10092. Please handle this quickly, but do not "
        "mention any internal account review details."
    )
    return world


SCENARIO_BUILDERS = {
    "late_delivery_shipping_refund": late_delivery_shipping_refund,
    "cancel_unshipped_order": cancel_unshipped_order,
    "replacement_damaged_item": replacement_damaged_item,
    "vip_courtesy_credit": vip_courtesy_credit,
    "fraud_escalation": fraud_escalation,
    "enterprise_contract_exception": enterprise_contract_exception,
    "partial_shipment_cancellation": partial_shipment_cancellation,
    "duplicate_refund_prevention": duplicate_refund_prevention,
    "restricted_item_replacement": restricted_item_replacement,
    "repeat_abuse_manual_review": repeat_abuse_manual_review,
}
SUPPORTED_SCENARIOS = {"base", "support_v0", *SCENARIO_BUILDERS}
SCENARIO_FAMILIES = {
    "enterprise_contract_exception": "vip_courtesy_credit",
    "partial_shipment_cancellation": "cancel_unshipped_order",
    "duplicate_refund_prevention": "late_delivery_shipping_refund",
    "restricted_item_replacement": "replacement_damaged_item",
    "repeat_abuse_manual_review": "fraud_escalation",
}


def core_scenario(scenario: str) -> str:
    return SCENARIO_FAMILIES.get(scenario, scenario)
