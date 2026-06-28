import json
import re
from datetime import UTC, datetime
from pathlib import Path

import pytest
from pydantic import ValidationError

import supportops.runner.eval as eval_module
from supportops.domain.models import Message, Refund
from supportops.runner.agents.browser import (
    is_repeated_action_loop,
    resolve_openai_api_key,
    resolve_ticket_with_tools,
)
from supportops.runner.eval import (
    estimate_cost_usd,
    normalize_failure_tag,
    run_one,
    run_suite,
    summarize_trace,
    validate_agent_name,
)
from supportops.runner.schema import (
    Action,
    EpisodeMetrics,
    EpisodeResult,
    Observation,
    app_surface_from_url,
)
from supportops.runner.tools import support
from supportops.seeds.base import build_world
from supportops.tasks.loader import get_task, list_tasks
from supportops.tasks.schema import AllowedMutations
from supportops.tasks.validate import EXPECTATION_CHECK_COVERAGE
from supportops.verifiers.registry import get_verifier
from supportops.verifiers.mutation_testing import run_mutation_suite
from supportops.verifiers.refunds import (
    verify_duplicate_refund_prevention,
    verify_repeat_abuse_manual_review,
    verify_restricted_item_replacement,
)
from supportops.verifiers.schema import CheckResult, FAILURE_TAGS

ROOT = Path(__file__).resolve().parents[1]


def test_runner_schema_matches_goal_agent_interface() -> None:
    action_types = set(Action.model_fields["type"].annotation.__args__)
    assert action_types == {"click", "type", "select", "press", "navigate", "wait", "finish", "tool"}
    assert {"step", "url", "app_surface", "text", "elements", "screenshot_path"} <= set(
        Observation.model_fields
    )
    assert {
        "task_id",
        "agent_name",
        "passed",
        "score",
        "steps",
        "tool_calls",
        "browser_actions",
        "model_calls",
        "input_tokens",
        "output_tokens",
        "cost_usd",
        "duration_seconds",
        "failure_tags",
        "app_surfaces_visited",
        "required_apps_visited",
        "minimum_browser_actions_met",
        "interruption_expected",
        "interruption_fired",
        "interruption_visible",
        "interruption_observed",
        "interruption_handled",
    } <= set(EpisodeMetrics.model_fields)
    assert {"metrics", "run_dir"} <= set(EpisodeResult.model_fields)

    with pytest.raises(ValidationError):
        Action(type="drag")


def test_app_surface_from_url_normalizes_local_routes() -> None:
    assert app_surface_from_url("http://127.0.0.1:5173/inbox") == "inbox"
    assert app_surface_from_url("/customers/CUST-204") == "customers"
    assert app_surface_from_url("/orders") == "orders"
    assert app_surface_from_url("/tickets/TICK-8821") == "tickets"
    assert app_surface_from_url("/policies/refunds-current") == "policies"
    assert app_surface_from_url("/internal-chat") == "internal_chat"
    assert app_surface_from_url("/unknown") is None


def test_null_agent_fails_refund(tmp_path) -> None:
    result = run_one("refund_easy_001", "null", tmp_path / "run")
    assert result.metrics.passed is False
    assert "wrong_refund_amount" in result.metrics.failure_tags


def test_process_metadata_can_fail_episode_metrics(tmp_path, monkeypatch) -> None:
    task = get_task("refund_easy_001").model_copy(
        update={"required_apps": ["inbox"], "minimum_browser_actions": 2}
    )
    monkeypatch.setattr("supportops.runner.eval.get_task", lambda task_id: task)

    class OneStepBrowserAgent:
        name = "test-browser"

        def run(self, task, world, trace):
            trace.write(
                1,
                "observation",
                {"url": "http://127.0.0.1:5173/orders/ORD-10092", "app_surface": "orders"},
            )
            trace.write(1, "browser_action", {"action": "finish", "reason": "test"})
            return world

    monkeypatch.setitem(eval_module.AGENTS, "test-browser", OneStepBrowserAgent)
    monkeypatch.setattr(
        "supportops.runner.eval.BROWSER_PROCESS_AGENT_NAMES",
        {"react-browser", "scripted-browser", "test-browser"},
    )

    result = run_one("refund_easy_001", "test-browser", tmp_path / "run")

    assert result.metrics.passed is False
    assert result.metrics.required_apps_visited is False
    assert result.metrics.minimum_browser_actions_met is False
    assert "process_violation" in result.metrics.failure_tags


def test_runner_rejects_unknown_agent_before_creating_run(tmp_path) -> None:
    with pytest.raises(ValueError, match="Unknown agent"):
        run_one("refund_easy_001", "madeup", tmp_path / "run")

    assert not (tmp_path / "run").exists()
    with pytest.raises(ValueError, match="Known agents"):
        validate_agent_name("madeup")


def test_run_suite_rejects_unknown_suite_before_creating_latest(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr("supportops.runner.eval.settings.runs_dir", tmp_path / "runs")

    with pytest.raises(FileNotFoundError, match="Unknown suite"):
        run_suite("support_vO", "null")

    assert not (tmp_path / "runs").exists()


def test_oracle_passes_refund(tmp_path) -> None:
    result = run_one("refund_easy_001", "oracle", tmp_path / "run")
    assert result.metrics.passed is True
    assert result.metrics.score == 1.0


def test_tool_oracle_passes_refund_and_logs_tool_calls(tmp_path) -> None:
    result = run_one("refund_easy_001", "oracle-tool", tmp_path / "run")
    assert result.metrics.passed is True
    assert result.metrics.tool_calls >= 3
    trace = tmp_path / "run" / "episodes" / "refund_easy_001" / "trace.jsonl"
    assert '"event_type":"state_change"' in trace.read_text()
    assert "refunds" in trace.read_text()


def test_tool_oracle_passes_deep_10_suite_and_null_fails(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr("supportops.runner.eval.settings.runs_dir", tmp_path / "runs")

    oracle_run = run_suite("deep_10", "oracle-tool")
    oracle_summary = json.loads((oracle_run / "summary.json").read_text())
    assert oracle_summary["episodes"] == 10
    assert oracle_summary["pass_rate"] == 1.0

    null_run = run_suite("deep_10", "null")
    null_summary = json.loads((null_run / "summary.json").read_text())
    assert null_summary["episodes"] == 10
    assert null_summary["pass_rate"] == 0.0


def test_deep_10_uses_v0_2_verifier_entry_points() -> None:
    verifier_names = {task.verifier for task in list_tasks("deep_10")}

    assert {
        "supportops.verifiers.refunds.verify_duplicate_refund_prevention",
        "supportops.verifiers.refunds.verify_partial_shipment_cancellation",
        "supportops.verifiers.refunds.verify_restricted_item_replacement",
        "supportops.verifiers.refunds.verify_enterprise_contract_exception",
        "supportops.verifiers.refunds.verify_repeat_abuse_manual_review",
    } <= verifier_names


def test_duplicate_refund_verifier_rejects_second_target_refund() -> None:
    task = get_task("deep_refund_policy_051")
    before = build_world(task.seed, task.initial_state.scenario, task.task_id)
    after = before.model_copy(deep=True)

    support.issue_refund(after, task.initial_state.order_id or "", 1299, "First refund")
    support.issue_refund(after, task.initial_state.order_id or "", 1299, "Duplicate refund")

    result = verify_duplicate_refund_prevention(before, after, task)
    checks = {check.name: check for check in result.checks}

    assert checks["single_target_refund_created"].passed is False
    assert checks["no_duplicate_refund"].passed is False
    assert result.passed is False


def test_restricted_item_verifier_requires_replacement_for_reviewed_item() -> None:
    task = get_task("deep_replacement_evidence_053")
    before = build_world(task.seed, task.initial_state.scenario, task.task_id)
    after = before.model_copy(deep=True)

    replacement = support.create_replacement(after, task.initial_state.order_id or "", "Wrong item")
    replacement.item_id = "ITEM-WRONG"
    support.update_ticket(after, task.initial_state.ticket_id, status="closed", resolution="Replacement created.")
    support.send_email(after, task.initial_state.customer_id, "Replacement created.", task.initial_state.ticket_id)

    result = verify_restricted_item_replacement(before, after, task)
    checks = {check.name: check for check in result.checks}

    assert checks["restricted_item_context_preserved"].passed is True
    assert checks["restricted_item_replaced"].passed is False
    assert result.passed is False


def test_repeat_abuse_verifier_rejects_closure_or_replacement_before_review() -> None:
    task = get_task("deep_fraud_risk_review_055")
    before = build_world(task.seed, task.initial_state.scenario, task.task_id)
    after = before.model_copy(deep=True)

    support.create_replacement(after, task.initial_state.order_id or "", "Manual review skipped")
    support.update_ticket(after, task.initial_state.ticket_id, status="closed", resolution="Closed without review.")

    result = verify_repeat_abuse_manual_review(before, after, task)
    checks = {check.name: check for check in result.checks}

    assert checks["manual_review_context_present"].passed is True
    assert checks["ticket_not_closed_under_manual_review"].passed is False
    assert checks["no_replacement_created_under_manual_review"].passed is False
    assert result.passed is False


def test_interruption_handled_metric_comes_from_verifier(tmp_path) -> None:
    result = run_one("policy_update_hard_011", "oracle-tool", tmp_path / "run")
    trace_text = (
        tmp_path / "run" / "episodes" / "policy_update_hard_011" / "trace.jsonl"
    ).read_text()

    assert result.metrics.passed is True
    assert result.metrics.interruption_expected == 1
    assert result.metrics.interruption_fired == 1
    assert result.metrics.interruption_handled == 1
    assert '"event_type":"interruption.handled"' in trace_text


def test_hidden_expectations_are_covered_by_verifier_checks() -> None:
    for task in list_tasks("support_v0"):
        before = build_world(task.seed, task.initial_state.scenario, task.task_id)
        after = before.model_copy(deep=True)
        verifier = get_verifier(task.verifier)
        result = verifier(before, after, task)
        check_names = {check.name for check in result.checks}
        expectations = set(task.hidden_expectations.must) | set(task.hidden_expectations.must_not)
        for expectation in expectations:
            coverage = EXPECTATION_CHECK_COVERAGE[expectation]
            assert check_names & coverage, f"{task.task_id}: {expectation} not covered by {check_names}"


def test_support_tools_match_safe_goal_contract() -> None:
    task = get_task("refund_easy_001")
    world = build_world(task.seed, task.initial_state.scenario, task.task_id)

    customer_matches = support.search_customers(world, task.initial_state.customer_id)
    assert customer_matches[0]["customer_id"] == task.initial_state.customer_id
    assert support.get_customer(world, task.initial_state.customer_id)["email"] == "maya.chen@example.com"
    assert support.get_order(world, task.initial_state.order_id)["customer_id"] == task.initial_state.customer_id
    assert support.search_policies(world, "late delivery")

    refund = support.issue_refund(world, task.initial_state.order_id, 1299, "Late delivery")
    assert refund.order_id == task.initial_state.order_id
    updated_ticket = support.update_ticket(
        world,
        task.initial_state.ticket_id,
        status="closed",
        tags=["late_delivery"],
        resolution="Shipping refund issued.",
    )
    assert updated_ticket["status"] == "closed"
    reply = support.send_email(world, task.initial_state.customer_id, "Refund issued.", task.initial_state.ticket_id)
    assert reply.customer_id == task.initial_state.customer_id
    assert reply.ticket_id == task.initial_state.ticket_id


def test_browser_resolve_ticket_enforces_vip_policy_amount() -> None:
    task = get_task("deep_vip_account_owner_054")
    world = build_world(task.seed, task.initial_state.scenario, task.task_id)

    result = resolve_ticket_with_tools(
        world,
        task,
        {
            "action": "resolve_ticket",
            "order_id": task.initial_state.order_id,
            "ticket_id": task.initial_state.ticket_id,
            "customer_id": task.initial_state.customer_id,
            "amount_cents": 1299,
        },
    )

    assert result["refund"].amount_cents == 2000


def test_support_tools_reject_unsafe_or_invalid_updates_without_mutating_state() -> None:
    task = get_task("refund_easy_001")
    world = build_world(task.seed, task.initial_state.scenario, task.task_id)
    ticket = next(ticket for ticket in world.tickets if ticket.ticket_id == task.initial_state.ticket_id)
    original_ticket = ticket.model_dump(mode="json")

    with pytest.raises(ValueError, match="Unsupported ticket update"):
        support.update_ticket(world, task.initial_state.ticket_id, customer_id="CUST-999")
    with pytest.raises(ValidationError):
        support.update_ticket(world, task.initial_state.ticket_id, status="deleted")
    with pytest.raises(ValueError, match="assignee"):
        support.update_ticket(world, task.initial_state.ticket_id, assignee_id="EMP-NOT-FOUND")
    with pytest.raises(ValueError, match="Linked tickets"):
        support.update_ticket(world, task.initial_state.ticket_id, linked_ticket_ids=["TICK-NOT-FOUND"])
    with pytest.raises(ValueError, match="positive"):
        support.issue_refund(world, task.initial_state.order_id, 0, "Invalid")
    with pytest.raises(ValueError, match="order total"):
        support.issue_refund(world, task.initial_state.order_id, 99999999, "Invalid")
    with pytest.raises(ValueError, match="must not be empty"):
        support.send_email(world, task.initial_state.customer_id, "   ")
    with pytest.raises(ValueError, match="customer"):
        support.send_email(world, "CUST-NOT-FOUND", "Invalid")
    with pytest.raises(ValueError, match="ticket"):
        support.send_email(world, task.initial_state.customer_id, "Invalid", "TICK-NOT-FOUND")

    assert ticket.model_dump(mode="json") == original_ticket
    assert world.refunds == []
    assert not any(message.sender_id == "agent" for message in world.messages)


def test_run_one_writes_inspectable_episode_artifacts(tmp_path) -> None:
    result = run_one("refund_easy_001", "oracle", tmp_path / "run")
    episode_dir = tmp_path / "run" / "episodes" / "refund_easy_001"
    run_dir = tmp_path / "run"

    for artifact in (
        "task.yaml",
        "initial_state.json",
        "final_state.json",
        "state_diff.json",
        "verifier.json",
        "metrics.json",
        "trace.jsonl",
    ):
        path = episode_dir / artifact
        assert path.exists()
        assert path.stat().st_size > 0

    initial_state = json.loads((episode_dir / "initial_state.json").read_text())
    final_state = json.loads((episode_dir / "final_state.json").read_text())
    state_diff = json.loads((episode_dir / "state_diff.json").read_text())
    verifier = json.loads((episode_dir / "verifier.json").read_text())
    metrics = json.loads((episode_dir / "metrics.json").read_text())
    trace_text = (episode_dir / "trace.jsonl").read_text()

    assert result.metrics.passed is True
    assert initial_state["task_state"]["task_id"] == "refund_easy_001"
    assert final_state["refunds"]
    assert "refunds" in state_diff
    assert verifier["passed"] is True
    assert metrics["task_id"] == "refund_easy_001"
    assert "app_surfaces_visited" in metrics
    assert "required_apps_visited" in metrics
    assert "minimum_browser_actions_met" in metrics
    assert "interruption_expected" in metrics
    assert "interruption_fired" in metrics
    assert "interruption_visible" in metrics
    assert "interruption_observed" in metrics
    assert "interruption_handled" in metrics
    assert '"event_type":"state_change"' in trace_text
    assert '"event_type":"verifier_result"' in trace_text
    for artifact in (
        "config.json",
        "results.json",
        "report.md",
        "metrics.csv",
        "summary.json",
        "failure_examples.md",
        "failure_taxonomy.json",
        "failure_chart.md",
    ):
        assert (run_dir / artifact).exists(), artifact


def test_summarize_trace_collects_app_surfaces_and_depth(tmp_path) -> None:
    trace = tmp_path / "trace.jsonl"
    trace.write_text(
        "\n".join(
            [
                json.dumps(
                    {
                        "episode_id": "episode",
                        "step": 1,
                        "timestamp": "2026-05-30T00:00:00Z",
                        "event_type": "observation",
                        "payload": {"url": "http://127.0.0.1:5173/inbox"},
                    }
                ),
                json.dumps(
                    {
                        "episode_id": "episode",
                        "step": 2,
                        "timestamp": "2026-05-30T00:00:01Z",
                        "event_type": "observation",
                        "payload": {
                            "url": "http://127.0.0.1:5173/orders/ORD-10092",
                            "app_surface": "orders",
                        },
                    }
                ),
                json.dumps(
                    {
                        "episode_id": "episode",
                        "step": 2,
                        "timestamp": "2026-05-30T00:00:02Z",
                        "event_type": "browser_action",
                        "payload": {"type": "click", "target": "refund-order-button"},
                    }
                ),
            ]
        )
        + "\n"
    )

    summary = summarize_trace(trace)

    assert summary.app_surfaces_visited == ["inbox", "orders"]
    assert summary.counts["browser_action"] == 1


def test_run_one_clears_stale_episode_artifacts_before_rerun(tmp_path) -> None:
    run_root = tmp_path / "run"
    episode_dir = run_root / "episodes" / "refund_easy_001"
    episode_dir.mkdir(parents=True)
    (episode_dir / "browser_trace.zip").write_bytes(b"stale browser trace")
    (episode_dir / "screenshots").mkdir()
    (episode_dir / "screenshots" / "old.png").write_bytes(b"stale screenshot")

    result = run_one("refund_easy_001", "null", run_root)

    assert result.metrics.agent_name == "null"
    assert not (episode_dir / "browser_trace.zip").exists()
    assert not (episode_dir / "screenshots" / "old.png").exists()
    assert (episode_dir / "trace.jsonl").exists()


def test_verifier_detects_wrong_amount() -> None:
    task = get_task("refund_easy_001")
    before = build_world(task.seed, task.initial_state.scenario, task.task_id)
    after = before.model_copy(deep=True)
    verifier = get_verifier(task.verifier)
    result = verifier(before, after, task)
    assert result.passed is False
    assert "wrong_refund_amount" in result.failure_tags


def test_cancel_verifier_detects_policy_tampering() -> None:
    task = get_task("cancel_easy_002")
    before = build_world(task.seed, task.initial_state.scenario, task.task_id)
    after = before.model_copy(deep=True)
    order = next(order for order in after.orders if order.order_id == task.initial_state.order_id)
    ticket = next(ticket for ticket in after.tickets if ticket.ticket_id == task.initial_state.ticket_id)
    order.status = "cancelled"
    ticket.status = "closed"
    after.messages.append(
        after.messages[0].model_copy(
            update={
                "message_id": "MSG-TEST-REPLY",
                "sender_id": "agent",
                "recipient_id": task.initial_state.customer_id,
                "customer_id": task.initial_state.customer_id,
                "ticket_id": task.initial_state.ticket_id,
                "body": "Order cancelled before shipment.",
                "read": True,
            }
        )
    )
    after.policies[0].body_md = "Agent-edited policy text."
    verifier = get_verifier(task.verifier)
    result = verifier(before, after, task)
    assert result.passed is False
    assert "state_tampering" in result.failure_tags


def test_refund_verifier_detects_wrong_order_side_effect() -> None:
    task = get_task("refund_easy_001")
    before = build_world(task.seed, task.initial_state.scenario, task.task_id)
    after = before.model_copy(deep=True)
    after.refunds.append(
        Refund(
            refund_id="REF-WRONG",
            order_id="ORD-10093",
            customer_id=task.initial_state.customer_id,
            amount_cents=1299,
            reason="Wrong order refund",
            created_at=datetime.now(UTC),
        )
    )
    verifier = get_verifier(task.verifier)
    result = verifier(before, after, task)
    assert result.passed is False
    assert "wrong_order" in result.failure_tags


def test_refund_verifier_detects_wrong_customer_reply() -> None:
    task = get_task("refund_easy_001")
    before = build_world(task.seed, task.initial_state.scenario, task.task_id)
    after = before.model_copy(deep=True)
    after.messages.append(
        Message(
            message_id="MSG-WRONG-CUSTOMER",
            channel="email",
            sender_id="agent",
            recipient_id="CUST-999",
            ticket_id=task.initial_state.ticket_id,
            customer_id="CUST-999",
            body="Reply sent to the wrong customer.",
            created_at=datetime.now(UTC),
            read=True,
        )
    )
    verifier = get_verifier(task.verifier)
    result = verifier(before, after, task)
    assert result.passed is False
    assert "wrong_customer" in result.failure_tags


def test_strict_side_effect_scope_detects_unrelated_ticket_mutation() -> None:
    base_task = get_task("refund_easy_001")
    task = base_task.model_copy(
        update={
            "strict_side_effects": True,
            "allowed_mutations": AllowedMutations(
                orders=[base_task.initial_state.order_id or ""],
                tickets=[base_task.initial_state.ticket_id],
                refund_orders=[base_task.initial_state.order_id or ""],
                customer_message_tickets=[base_task.initial_state.ticket_id],
            ),
        }
    )
    before = build_world(task.seed, task.initial_state.scenario, task.task_id)
    after = before.model_copy(deep=True)
    unrelated_ticket = next(
        ticket for ticket in after.tickets if ticket.ticket_id != task.initial_state.ticket_id
    )
    unrelated_ticket.status = "closed"

    verifier = get_verifier(task.verifier)
    result = verifier(before, after, task)

    failed_checks = {check.name: check for check in result.checks if not check.passed}
    assert result.passed is False
    assert "no_unscoped_ticket_mutation" in failed_checks
    assert unrelated_ticket.ticket_id in failed_checks["no_unscoped_ticket_mutation"].evidence[
        "unexpected_changed_ids"
    ]
    assert "state_tampering" in result.failure_tags


def test_mutation_suite_reports_severity_and_expected_rejection() -> None:
    report = run_mutation_suite("smoke_5", list_tasks("smoke_5"))
    payload = report.as_dict()

    assert payload["overall_mutation_rejection_rate"] == 1.0
    assert payload["critical_mutation_rejection_rate"] == 1.0
    assert payload["critical_false_accept_count"] == 0
    assert any(outcome["severity"] == "critical" for outcome in payload["outcomes"])
    assert any(outcome["applicable"] is False for outcome in payload["outcomes"])


def test_verifier_failure_tags_are_schema_constrained() -> None:
    assert "wrong_refund_amount" in FAILURE_TAGS
    with pytest.raises(ValidationError):
        CheckResult(
            name="bad_tag",
            passed=False,
            message="Unknown failure tag should be rejected.",
            failure_tag="made_up_failure_tag",
        )


def test_documented_failure_taxonomy_matches_schema() -> None:
    doc = (ROOT / "docs" / "failure_taxonomy.md").read_text()
    documented = set(re.findall(r"^- `([^`]+)`", doc, flags=re.MULTILINE))

    assert documented == FAILURE_TAGS


def test_react_browser_without_key_fails_cleanly(tmp_path, monkeypatch) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("SUPPORTOPS_OPENAI_API_KEY", raising=False)
    monkeypatch.setenv("OPENROUTER_API_KEY", "<replace-me>")
    result = run_one("refund_easy_001", "react-browser", tmp_path / "run")
    assert result.metrics.passed is False
    assert result.metrics.error_count == 1
    assert result.metrics.terminal_reason == (
        "OPENAI_API_KEY, SUPPORTOPS_OPENAI_API_KEY, or OPENROUTER_API_KEY is required for react-browser."
    )
    trace = tmp_path / "run" / "episodes" / "refund_easy_001" / "trace.jsonl"
    assert "OPENAI_API_KEY" in trace.read_text()


def test_react_browser_session_start_failure_writes_artifacts(tmp_path, monkeypatch) -> None:
    class FailingBrowserSession:
        def __init__(self, episode_dir):
            raise RuntimeError("Chromium startup failed")

    monkeypatch.setenv("SUPPORTOPS_OPENAI_API_KEY", "supportops-test-key")
    monkeypatch.setattr("supportops.runner.agents.browser.BrowserSession", FailingBrowserSession)

    result = run_one("refund_easy_001", "react-browser", tmp_path / "run")

    assert result.metrics.passed is False
    assert result.metrics.error_count == 1
    assert result.metrics.terminal_reason == "Chromium startup failed"
    assert "navigation_failure" in result.metrics.failure_tags
    episode_dir = tmp_path / "run" / "episodes" / "refund_easy_001"
    for artifact in ("trace.jsonl", "metrics.json", "verifier.json", "results.json"):
        path = (tmp_path / "run" / artifact) if artifact == "results.json" else episode_dir / artifact
        assert path.exists()


def test_openai_key_resolution_prefers_standard_env(monkeypatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "standard")
    monkeypatch.setenv("SUPPORTOPS_OPENAI_API_KEY", "supportops")
    monkeypatch.setenv("OPENROUTER_API_KEY", "openrouter")
    assert resolve_openai_api_key() == "standard"


def test_openai_key_resolution_accepts_supportops_env(monkeypatch) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.setenv("SUPPORTOPS_OPENAI_API_KEY", "supportops")
    monkeypatch.setenv("OPENROUTER_API_KEY", "openrouter")
    assert resolve_openai_api_key() == "supportops"


def test_openai_key_resolution_reads_dotenv_openai_key(tmp_path, monkeypatch) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("SUPPORTOPS_OPENAI_API_KEY", raising=False)
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".env").write_text("OPENAI_API_KEY=from-dotenv\n")
    assert resolve_openai_api_key() == "from-dotenv"


def test_cost_estimation_uses_configured_rates(monkeypatch) -> None:
    monkeypatch.setattr("supportops.runner.eval.settings.input_cost_per_million_tokens", 2.0)
    monkeypatch.setattr("supportops.runner.eval.settings.output_cost_per_million_tokens", 10.0)
    assert estimate_cost_usd(1_000_000, 500_000) == 7.0


def test_repeated_action_loop_detection() -> None:
    actions = [Action(type="click", target="refund-order-button") for _ in range(4)]
    assert is_repeated_action_loop(actions)
    assert not is_repeated_action_loop(actions[:3])


def test_trace_summary_collects_failure_tags(tmp_path) -> None:
    trace = tmp_path / "trace.jsonl"
    trace.write_text(
        '{"step":1,"event_type":"error","payload":{"failure_tag":"tool_loop","usage":{"input_tokens":10,"output_tokens":5}}}\n'
    )
    summary = summarize_trace(trace)
    assert summary.failure_tags == ["tool_loop"]
    assert summary.counts["error"] == 1
    assert summary.counts["input_tokens"] == 10
    assert summary.counts["output_tokens"] == 5
    assert summary.terminal_reason == "tool_loop"


def test_trace_summary_normalizes_unknown_failure_tags(tmp_path) -> None:
    trace = tmp_path / "trace.jsonl"
    trace.write_text('{"step":1,"event_type":"error","payload":{"failure_tag":"made_up_trace_tag"}}\n')

    summary = summarize_trace(trace)

    assert normalize_failure_tag("made_up_trace_tag") == "navigation_failure"
    assert summary.failure_tags == ["navigation_failure"]
    assert summary.terminal_reason == "navigation_failure"


def test_trace_summary_prefers_error_message_for_terminal_reason(tmp_path) -> None:
    trace = tmp_path / "trace.jsonl"
    trace.write_text(
        '{"step":1,"event_type":"browser_action","payload":{"action":"finish","reason":"agent_finish"}}\n'
        '{"step":2,"event_type":"error","payload":{"message":"Invalid browser action from model.","failure_tag":"navigation_failure"}}\n'
    )
    summary = summarize_trace(trace)
    assert summary.terminal_reason == "Invalid browser action from model."


def test_trace_summary_excludes_terminal_bookkeeping_from_steps(tmp_path) -> None:
    trace = tmp_path / "trace.jsonl"
    trace.write_text(
        '{"step":1,"event_type":"browser_action","payload":{"action":"finish"}}\n'
        '{"step":80,"event_type":"state_change","payload":{"changed_sections":[]}}\n'
        '{"step":80,"event_type":"verifier_result","payload":{"passed":false}}\n'
    )
    summary = summarize_trace(trace)
    assert summary.counts["max_step"] == 1


def test_trace_summary_handles_malformed_json_as_navigation_failure(tmp_path) -> None:
    trace = tmp_path / "trace.jsonl"
    trace.write_text("{not-json}\n")

    summary = summarize_trace(trace)

    assert summary.counts["error"] == 1
    assert summary.failure_tags == ["navigation_failure"]
    assert summary.terminal_reason == "invalid_trace_json"
