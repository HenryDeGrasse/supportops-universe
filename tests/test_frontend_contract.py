from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
WEB_SRC = ROOT / "apps" / "web" / "src"


def test_frontend_contains_goal_file_structure() -> None:
    required_files = [
        "App.tsx",
        "api/client.ts",
        "components/Layout.tsx",
        "components/SearchBox.tsx",
        "components/DataTable.tsx",
        "components/StatusBadge.tsx",
        "components/MessageComposer.tsx",
        "routes/Inbox.tsx",
        "routes/Customers.tsx",
        "routes/CustomerDetail.tsx",
        "routes/Orders.tsx",
        "routes/OrderDetail.tsx",
        "routes/Tickets.tsx",
        "routes/TicketDetail.tsx",
        "routes/Policies.tsx",
        "routes/PolicyDetail.tsx",
        "routes/InternalChat.tsx",
    ]
    for relative_path in required_files:
        assert (WEB_SRC / relative_path).exists(), relative_path


def test_frontend_exposes_required_browser_agent_routes() -> None:
    app = (WEB_SRC / "App.tsx").read_text()
    for route in (
        "/inbox",
        "/customers",
        "/orders",
        "/tickets",
        "/policies",
        "/internal-chat",
        "/customers/",
        "/orders/",
        "/tickets/",
        "/policies/",
    ):
        assert route in app


def test_frontend_exposes_required_stable_testids() -> None:
    source = "\n".join(path.read_text() for path in WEB_SRC.rglob("*.tsx"))
    required_testids = {
        "messages-table",
        "message-search-input",
        "message-ticket-filter-input",
        "message-customer-filter-input",
        "message-detail",
        "message-body-input",
        "send-message-button",
        "message-error",
        "customers-table",
        "customer-detail",
        "customer-note-input",
        "add-customer-note-button",
        "customer-action-error",
        "customer-action-status",
        "orders-table",
        "order-detail",
        "refund-amount-input",
        "order-action-reason-input",
        "refund-order-button",
        "replacement-order-button",
        "cancel-order-button",
        "order-action-error",
        "order-action-status",
        "tickets-table",
        "ticket-detail",
        "ticket-status-select",
        "ticket-priority-select",
        "ticket-tags-input",
        "ticket-resolution-input",
        "update-ticket-button",
        "create-ticket-error",
        "ticket-action-error",
        "ticket-action-status",
        "policies-table",
        "policy-search-input",
        "policy-detail",
        "policy-comparison",
        "internal-chat",
        "internal-chat-body-input",
        "internal-chat-message-list",
        "send-internal-chat-button",
        "internal-chat-error",
        "internal-chat-status",
    }
    for testid in sorted(required_testids):
        assert f'data-testid="{testid}"' in source or f'testId="{testid}"' in source


def test_internal_chat_page_shows_scheduled_chat_interruptions() -> None:
    source = (WEB_SRC / "routes" / "InternalChat.tsx").read_text()

    assert 'api<any[]>("/api/messages")' in source
    assert 'message.channel === "internal" || message.channel === "chat"' in source
