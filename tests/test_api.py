from fastapi.testclient import TestClient

from supportops.api.main import app
from supportops.domain.store import save_world
from supportops.seeds.base import build_world

ADMIN_HEADERS = {"X-SupportOps-Admin": "true"}


def test_fastapi_exposes_goal_route_contract() -> None:
    route_contract = {
        ("GET", "/api/health"),
        ("GET", "/api/customers"),
        ("GET", "/api/customers/{customer_id}"),
        ("PATCH", "/api/customers/{customer_id}"),
        ("POST", "/api/customers/{customer_id}/notes"),
        ("GET", "/api/orders"),
        ("GET", "/api/orders/{order_id}"),
        ("POST", "/api/orders/{order_id}/refund"),
        ("POST", "/api/orders/{order_id}/replacement"),
        ("POST", "/api/orders/{order_id}/cancel"),
        ("GET", "/api/tickets"),
        ("GET", "/api/tickets/{ticket_id}"),
        ("POST", "/api/tickets"),
        ("PATCH", "/api/tickets/{ticket_id}"),
        ("POST", "/api/tickets/{ticket_id}/notes"),
        ("GET", "/api/messages"),
        ("GET", "/api/messages/{message_id}"),
        ("POST", "/api/messages/send"),
        ("PATCH", "/api/messages/{message_id}/read"),
        ("GET", "/api/policies"),
        ("GET", "/api/policies/search"),
        ("GET", "/api/policies/{policy_id}"),
        ("GET", "/api/policies/{policy_id}/compare"),
        ("POST", "/api/admin/reset"),
        ("GET", "/api/admin/state"),
        ("GET", "/api/admin/diff"),
        ("GET", "/api/admin/task"),
    }
    exposed_routes = {
        (method, route.path)
        for route in app.routes
        for method in getattr(route, "methods", set())
        if method not in {"HEAD", "OPTIONS"}
    }
    assert route_contract <= exposed_routes


def test_health_and_customers() -> None:
    save_world(build_world(42, "base"))
    client = TestClient(app)
    assert client.get("/api/health").json() == {"status": "ok"}
    customers = client.get("/api/customers").json()
    assert len(customers) == 20


def test_core_list_endpoints_have_deterministic_ordering() -> None:
    save_world(build_world(42, "base"))
    client = TestClient(app)

    customers = client.get("/api/customers").json()
    orders = client.get("/api/orders").json()
    tickets = client.get("/api/tickets").json()
    messages = client.get("/api/messages").json()
    policies = client.get("/api/policies").json()

    assert [customer["customer_id"] for customer in customers] == sorted(
        customer["customer_id"] for customer in customers
    )
    assert [order["order_id"] for order in orders] == sorted(order["order_id"] for order in orders)
    assert [ticket["ticket_id"] for ticket in tickets] == sorted(
        ticket["ticket_id"] for ticket in tickets
    )
    assert [message["created_at"] for message in messages] == sorted(
        (message["created_at"] for message in messages),
        reverse=True,
    )
    assert [(policy["title"], not policy["current"], policy["version"]) for policy in policies] == sorted(
        (policy["title"], not policy["current"], policy["version"]) for policy in policies
    )


def test_customer_account_status_update() -> None:
    save_world(build_world(42, "base"))
    client = TestClient(app)
    response = client.patch("/api/customers/CUST-204", json={"account_status": "restricted"})
    assert response.status_code == 200
    assert response.json()["account_status"] == "restricted"
    detail = client.get("/api/customers/CUST-204").json()
    assert detail["customer"]["account_status"] == "restricted"


def test_refund_endpoint_updates_state() -> None:
    save_world(build_world(42, "late_delivery_shipping_refund"))
    client = TestClient(app)
    response = client.post("/api/orders/ORD-10092/refund", json={"amount_cents": 1299, "reason": "Late delivery"})
    assert response.status_code == 200
    state = client.get("/api/admin/state", headers=ADMIN_HEADERS).json()
    assert state["refunds"][0]["amount_cents"] == 1299
    detail = client.get("/api/orders/ORD-10092").json()
    assert detail["refunds"][0]["amount_cents"] == 1299
    assert detail["order"]["shipments"][0]["delivered_at"] is not None


def test_api_rejects_invalid_order_mutations_without_state_change() -> None:
    save_world(build_world(42, "late_delivery_shipping_refund"))
    client = TestClient(app)

    bad_refund = client.post("/api/orders/ORD-10092/refund", json={"amount_cents": 0, "reason": "Invalid"})
    bad_replacement = client.post("/api/orders/ORD-10092/replacement", json={"item_id": "ITEM-10001", "reason": ""})
    excessive_refund = client.post(
        "/api/orders/ORD-10092/refund",
        json={"amount_cents": 99999999, "reason": "Invalid"},
    )
    wrong_item_replacement = client.post(
        "/api/orders/ORD-10092/replacement",
        json={"item_id": "ITEM-NOT-ON-ORDER", "reason": "Invalid"},
    )

    assert bad_refund.status_code == 422
    assert bad_replacement.status_code == 422
    assert excessive_refund.status_code == 422
    assert wrong_item_replacement.status_code == 422
    state = client.get("/api/admin/state", headers=ADMIN_HEADERS).json()
    assert state["refunds"] == []
    assert state["replacements"] == []


def test_admin_state_and_diff_show_durable_action_changes() -> None:
    world = build_world(42, "late_delivery_shipping_refund", "refund_easy_001")
    save_world(world, "initial")
    save_world(world, "current")
    client = TestClient(app)

    response = client.post(
        "/api/orders/ORD-10092/refund",
        json={"amount_cents": 1299, "reason": "Late delivery"},
    )

    assert response.status_code == 200
    state = client.get("/api/admin/state", headers=ADMIN_HEADERS).json()
    diff = client.get("/api/admin/diff", headers=ADMIN_HEADERS).json()
    task_state = client.get("/api/admin/task", headers=ADMIN_HEADERS).json()
    assert state["task_state"]["task_id"] == "refund_easy_001"
    assert state["refunds"][0]["order_id"] == "ORD-10092"
    assert diff["refunds"]["before"] == []
    assert diff["refunds"]["after"][0]["amount_cents"] == 1299
    assert task_state["task_id"] == "refund_easy_001"


def test_replacement_endpoint_is_visible_in_order_detail() -> None:
    save_world(build_world(42, "replacement_damaged_item"))
    client = TestClient(app)
    response = client.post("/api/orders/ORD-10092/replacement", json={"item_id": "ITEM-10001", "reason": "Damaged item"})
    assert response.status_code == 200
    detail = client.get("/api/orders/ORD-10092").json()
    assert detail["replacements"][0]["item_id"] == "ITEM-10001"
    assert detail["replacements"][0]["reason"] == "Damaged item"


def test_ticket_create_and_assignment_update() -> None:
    save_world(build_world(42, "base"))
    client = TestClient(app)
    created = client.post(
        "/api/tickets",
        json={
            "customer_id": "CUST-204",
            "order_id": "ORD-10084",
            "summary": "Escalate delivery issue",
            "priority": "high",
        },
    )
    assert created.status_code == 200
    ticket_id = created.json()["ticket_id"]
    updated = client.patch(
        f"/api/tickets/{ticket_id}",
        json={"status": "escalated", "priority": "urgent", "assignee_id": "EMP-002", "tags": ["fraud_review"]},
    )
    assert updated.status_code == 200
    payload = updated.json()
    assert payload["status"] == "escalated"
    assert payload["priority"] == "urgent"
    assert payload["assignee_id"] == "EMP-002"
    assert payload["tags"] == ["fraud_review"]


def test_api_rejects_invalid_ticket_and_customer_mutations_without_state_change() -> None:
    save_world(build_world(42, "base"))
    client = TestClient(app)

    bad_create = client.post(
        "/api/tickets",
        json={"customer_id": "CUST-204", "summary": "", "priority": "immediate"},
    )
    missing_customer = client.post(
        "/api/tickets",
        json={"customer_id": "CUST-NOT-FOUND", "summary": "Invalid ticket", "priority": "normal"},
    )
    wrong_customer_order = client.post(
        "/api/tickets",
        json={"customer_id": "CUST-001", "order_id": "ORD-10092", "summary": "Invalid ticket"},
    )
    bad_ticket_patch = client.patch("/api/tickets/TICK-8821", json={"status": "deleted"})
    bad_assignee_patch = client.patch("/api/tickets/TICK-8821", json={"assignee_id": "EMP-NOT-FOUND"})
    bad_link_patch = client.patch("/api/tickets/TICK-8821", json={"linked_ticket_ids": ["TICK-NOT-FOUND"]})
    bad_customer_patch = client.patch("/api/customers/CUST-204", json={"account_status": "banned"})

    assert bad_create.status_code == 422
    assert missing_customer.status_code == 422
    assert wrong_customer_order.status_code == 422
    assert bad_ticket_patch.status_code == 422
    assert bad_assignee_patch.status_code == 422
    assert bad_link_patch.status_code == 422
    assert bad_customer_patch.status_code == 422
    ticket = client.get("/api/tickets/TICK-8821").json()["ticket"]
    customer = client.get("/api/customers/CUST-204").json()["customer"]
    assert ticket["status"] == "open"
    assert customer["account_status"] == "active"


def test_messages_support_read_state_and_internal_channel() -> None:
    save_world(build_world(42, "base"))
    client = TestClient(app)
    sent = client.post(
        "/api/messages/send",
        json={"channel": "internal", "sender_id": "agent", "recipient_id": "policy-ops", "body": "Can you confirm policy?"},
    )
    assert sent.status_code == 200
    message_id = sent.json()["message_id"]
    internal = client.get("/api/messages?channel=internal").json()
    assert any(message["message_id"] == message_id for message in internal)
    read = client.patch(f"/api/messages/{message_id}/read").json()
    assert read["read"] is True


def test_api_rejects_invalid_messages_and_empty_notes_without_state_change() -> None:
    save_world(build_world(42, "base"))
    client = TestClient(app)

    bad_channel = client.post("/api/messages/send", json={"channel": "sms", "body": "Unsupported"})
    empty_body = client.post("/api/messages/send", json={"channel": "email", "body": ""})
    missing_customer = client.post(
        "/api/messages/send",
        json={"channel": "email", "customer_id": "CUST-NOT-FOUND", "body": "Invalid"},
    )
    missing_ticket = client.post(
        "/api/messages/send",
        json={"channel": "email", "ticket_id": "TICK-NOT-FOUND", "body": "Invalid"},
    )
    wrong_customer_ticket = client.post(
        "/api/messages/send",
        json={"channel": "email", "customer_id": "CUST-001", "ticket_id": "TICK-8821", "body": "Invalid"},
    )
    empty_customer_note = client.post("/api/customers/CUST-204/notes", json={"body": ""})
    empty_ticket_note = client.post("/api/tickets/TICK-8821/notes", json={"body": ""})

    assert bad_channel.status_code == 422
    assert empty_body.status_code == 422
    assert missing_customer.status_code == 422
    assert missing_ticket.status_code == 422
    assert wrong_customer_ticket.status_code == 422
    assert empty_customer_note.status_code == 422
    assert empty_ticket_note.status_code == 422
    state = client.get("/api/admin/state", headers=ADMIN_HEADERS).json()
    assert len(state["messages"]) == 150
    assert state["internal_notes"] == []


def test_messages_support_search_and_ticket_customer_filters() -> None:
    save_world(build_world(42, "late_delivery_shipping_refund"))
    client = TestClient(app)
    by_query = client.get("/api/messages?q=ORD-10092").json()
    assert by_query
    assert all("ORD-10092" in message["body"] or "ORD-10092" in message["message_id"] for message in by_query)
    by_ticket = client.get("/api/messages?ticket_id=TICK-8821").json()
    assert by_ticket
    assert all(message["ticket_id"] == "TICK-8821" for message in by_ticket)
    by_customer = client.get("/api/messages?customer_id=CUST-204").json()
    assert by_customer
    assert all(message["customer_id"] == "CUST-204" for message in by_customer)


def test_policy_compare_links_current_and_archived_versions() -> None:
    save_world(build_world(42, "base"))
    client = TestClient(app)
    current = client.get("/api/policies/refund_policy_v2/compare")
    assert current.status_code == 200
    assert current.json()["related_policy"]["policy_id"] == "refund_policy_v1"
    assert current.json()["relationship"] == "selected_supersedes_related"
    archived = client.get("/api/policies/refund_policy_v1/compare").json()
    assert archived["related_policy"]["policy_id"] == "refund_policy_v2"
    assert archived["relationship"] == "related_supersedes_selected"


def test_admin_reset_refreshes_initial_diff_baseline() -> None:
    save_world(build_world(42, "late_delivery_shipping_refund"), "current")
    save_world(build_world(42, "late_delivery_shipping_refund"), "initial")
    client = TestClient(app)
    response = client.post(
        "/api/admin/reset",
        json={"seed": 43, "scenario": "cancel_unshipped_order"},
        headers=ADMIN_HEADERS,
    )
    assert response.status_code == 200
    assert client.get("/api/admin/diff", headers=ADMIN_HEADERS).json() == {}


def test_admin_reset_task_id_uses_task_seed_and_scenario() -> None:
    save_world(build_world(42, "base"), "current")
    save_world(build_world(42, "base"), "initial")
    client = TestClient(app)

    response = client.post(
        "/api/admin/reset",
        json={"seed": 999, "scenario": "base", "task_id": "refund_easy_001"},
        headers=ADMIN_HEADERS,
    )

    assert response.status_code == 200
    state = response.json()["state"]
    assert state["task_state"]["task_id"] == "refund_easy_001"
    assert state["task_state"]["seed"] == 1042
    assert state["task_state"]["scenario"] == "late_delivery_shipping_refund"
    assert state["orders"][0]["order_id"] == "ORD-10092"


def test_admin_reset_rejects_unknown_task_without_state_change() -> None:
    save_world(build_world(42, "cancel_unshipped_order"), "current")
    save_world(build_world(42, "cancel_unshipped_order"), "initial")
    client = TestClient(app)
    before = client.get("/api/admin/state", headers=ADMIN_HEADERS).json()

    response = client.post(
        "/api/admin/reset",
        json={"task_id": "madeup_task"},
        headers=ADMIN_HEADERS,
    )

    assert response.status_code == 422
    assert "Unknown task" in response.json()["detail"]
    assert client.get("/api/admin/state", headers=ADMIN_HEADERS).json() == before


def test_admin_reset_rejects_unknown_scenario_without_state_change() -> None:
    save_world(build_world(42, "cancel_unshipped_order"), "current")
    save_world(build_world(42, "cancel_unshipped_order"), "initial")
    client = TestClient(app)
    before = client.get("/api/admin/state", headers=ADMIN_HEADERS).json()

    response = client.post(
        "/api/admin/reset",
        json={"seed": 43, "scenario": "cancel_unshiped_order"},
        headers=ADMIN_HEADERS,
    )

    assert response.status_code == 422
    assert "Unsupported scenario" in response.json()["detail"]
    assert client.get("/api/admin/state", headers=ADMIN_HEADERS).json() == before


def test_admin_routes_are_hidden_without_admin_header() -> None:
    save_world(build_world(42, "base"))
    client = TestClient(app)
    assert client.get("/api/admin/state").status_code == 404
    assert client.post("/api/admin/reset", json={"seed": 42}).status_code == 404
