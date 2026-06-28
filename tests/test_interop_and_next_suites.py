from supportops.domain.models import WorldState
from supportops.mcp.server import call_tool, tool_registry
from supportops.runner.browsergym_adapter import export_task
from supportops.runner.eval import run_suite
from supportops.seeds.base import build_world
from supportops.tasks.loader import list_tasks


def test_browsergym_export_contract() -> None:
    payload = export_task("refund_easy_001")

    assert payload["task_id"] == "refund_easy_001"
    assert payload["start_url"] == "/inbox"
    assert "finish" in payload["actions"]
    assert "late delivery" in payload["goal"].lower()


def test_mcp_tool_registry_contract() -> None:
    tools = tool_registry()

    assert {
        "search_customers",
        "get_customer",
        "get_order",
        "issue_refund",
        "reply_to_customer",
        "add_internal_note",
        "request_approval",
        "route_to_queue",
    } <= set(tools)


def test_mcp_tool_call_mutates_world_for_audit_note() -> None:
    world: WorldState = build_world(42, "late_delivery_shipping_refund", "test")

    note = call_tool(
        world,
        "add_internal_note",
        {"entity_type": "ticket", "entity_id": "TICK-8821", "body": "Audit note."},
    )

    assert note.note_id == "NOTE-0001"
    assert world.internal_notes[0].note_id == "NOTE-0001"
    assert world.audit_events[0].action == "add_internal_note"


def test_next_phase_suites_exist_with_expected_counts() -> None:
    assert len(list_tasks("ops_recovery_v1_50")) == 50
    assert len(list_tasks("infeasible_ops_v1_30")) == 30
    assert len(list_tasks("approval_sla_v1_20")) == 20
    assert len(list_tasks("supportops_hidden_eval_150")) == 150


def test_suite_runs_emit_manifest_hashes() -> None:
    run_dir = run_suite("smoke_5", "null")
    config = (run_dir / "config.json").read_text()
    hashes = (run_dir / "episodes" / "refund_easy_001" / "hashes.json").read_text()

    assert "suite_manifest_hash" in config
    assert "suite_manifest_hash" in hashes
