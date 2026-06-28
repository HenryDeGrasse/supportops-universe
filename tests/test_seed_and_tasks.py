import pytest
from pydantic import ValidationError

from supportops.domain.models import (
    Customer,
    InternalNote,
    Message,
    Order,
    OrderItem,
    PolicyDocument,
    Refund,
    RiskFlag,
    Shipment,
    TaskState,
    Ticket,
    WorldState,
)
from supportops.seeds import scenarios
from supportops.seeds.scenarios import cancellation, escalation, fraud, refund, replacement, shipping
from supportops.seeds.base import SUPPORTED_SCENARIOS, build_world, core_scenario
from supportops.seeds import customers, employees, messages, orders, policies, tickets
from supportops.tasks.schema import (
    AllowedMutations,
    HiddenExpectations,
    InitialStateSpec,
    InterruptionSpec,
    TaskSpec,
)
from supportops.tasks.loader import get_task, list_tasks
from supportops.tasks.validate import SuiteValidation, is_supported_start_url, validate_suite, validate_task


def test_seed_is_deterministic() -> None:
    first = build_world(42, "late_delivery_shipping_refund")
    second = build_world(42, "late_delivery_shipping_refund")
    assert first.model_dump(mode="json") == second.model_dump(mode="json")
    assert len(first.customers) == 20
    assert len(first.orders) == 100
    assert len(first.tickets) == 40
    assert len(first.messages) == 150
    assert len(first.policies) == 10


def test_seed_rejects_unknown_scenario() -> None:
    with pytest.raises(ValueError, match="Unsupported scenario"):
        build_world(42, "late_delivery_shippng_refund")


def test_domain_model_exposes_required_supportops_entities_and_fields() -> None:
    required_fields = {
        Customer: {
            "customer_id",
            "name",
            "email",
            "tier",
            "region",
            "risk_score",
            "account_owner_id",
        },
        Order: {
            "order_id",
            "customer_id",
            "status",
            "created_at",
            "delivered_at",
            "total_cents",
            "currency",
            "items",
            "shipments",
        },
        OrderItem: {"item_id", "sku", "name", "quantity", "unit_price_cents"},
        Shipment: {
            "shipment_id",
            "order_id",
            "status",
            "carrier",
            "tracking_number",
            "shipped_at",
            "delivered_at",
        },
        Refund: {
            "refund_id",
            "order_id",
            "customer_id",
            "amount_cents",
            "reason",
            "created_at",
        },
        Ticket: {
            "ticket_id",
            "customer_id",
            "status",
            "priority",
            "assignee_id",
            "tags",
            "summary",
            "resolution",
        },
        Message: {
            "message_id",
            "channel",
            "sender_id",
            "recipient_id",
            "ticket_id",
            "body",
            "created_at",
            "read",
        },
        PolicyDocument: {
            "policy_id",
            "title",
            "version",
            "effective_at",
            "body_md",
            "supersedes_policy_id",
        },
        RiskFlag: {"flag_id", "customer_id", "kind", "severity", "description", "active"},
        InternalNote: {"note_id", "entity_type", "entity_id", "author_id", "body", "created_at"},
        TaskState: {"task_id", "seed", "scenario", "step", "interruptions_fired"},
    }
    for model, fields in required_fields.items():
        assert fields <= set(model.model_fields), model.__name__

    world_collections = {
        "customers",
        "employees",
        "orders",
        "refunds",
        "replacements",
        "tickets",
        "messages",
        "policies",
        "risk_flags",
        "internal_notes",
    }
    assert world_collections <= set(WorldState.model_fields)


def test_documented_seed_modules_are_importable() -> None:
    assert callable(employees.generate_employees)
    assert callable(customers.generate_customers)
    assert callable(orders.generate_orders)
    assert callable(tickets.generate_tickets)
    assert callable(messages.generate_messages)
    assert callable(policies.generate_policies)
    assert callable(refund.late_delivery_shipping_refund)
    assert callable(refund.duplicate_refund_prevention)
    assert callable(refund.enterprise_contract_exception)
    assert callable(cancellation.cancel_unshipped_order)
    assert callable(cancellation.partial_shipment_cancellation)
    assert callable(replacement.replacement_damaged_item)
    assert callable(replacement.restricted_item_replacement)
    assert callable(escalation.fraud_escalation)
    assert callable(escalation.repeat_abuse_manual_review)
    assert callable(fraud.fraud_escalation)
    assert callable(fraud.repeat_abuse_manual_review)
    assert callable(shipping.duplicate_refund_prevention)
    assert callable(shipping.late_delivery_shipping_refund)
    assert callable(scenarios.late_delivery_shipping_refund)
    assert callable(scenarios.cancel_unshipped_order)
    assert callable(scenarios.replacement_damaged_item)
    assert callable(scenarios.fraud_escalation)
    assert callable(scenarios.enterprise_contract_exception)
    assert callable(scenarios.partial_shipment_cancellation)
    assert callable(scenarios.duplicate_refund_prevention)
    assert callable(scenarios.restricted_item_replacement)
    assert callable(scenarios.repeat_abuse_manual_review)


def test_v0_2_scenario_families_are_seed_supported_and_core_mapped() -> None:
    expected = {
        "enterprise_contract_exception": "vip_courtesy_credit",
        "partial_shipment_cancellation": "cancel_unshipped_order",
        "duplicate_refund_prevention": "late_delivery_shipping_refund",
        "restricted_item_replacement": "replacement_damaged_item",
        "repeat_abuse_manual_review": "fraud_escalation",
    }
    assert set(expected) <= SUPPORTED_SCENARIOS
    for scenario, family in expected.items():
        world = build_world(42, scenario)
        assert world.task_state.scenario == scenario
        assert core_scenario(scenario) == family


def test_partial_cancellation_seed_has_consistent_unshipped_order() -> None:
    world = build_world(42, "partial_shipment_cancellation")
    order = next(order for order in world.orders if order.order_id == "ORD-10092")

    assert order.status == "placed"
    assert order.delivered_at is None
    assert order.shipments
    assert all(shipment.status == "pending" for shipment in order.shipments)
    assert all(shipment.shipped_at is None for shipment in order.shipments)
    assert all(shipment.delivered_at is None for shipment in order.shipments)


def test_pilot_suite_has_15_tasks() -> None:
    tasks = list_tasks("pilot_15")
    assert len(tasks) == 15
    assert get_task("refund_easy_001").initial_state.order_id == "ORD-10092"


def test_unknown_suite_name_fails_loudly() -> None:
    with pytest.raises(FileNotFoundError, match="Unknown suite"):
        list_tasks("support_vO")


def test_smoke_suite_has_5_tasks_and_validates() -> None:
    tasks = list_tasks("smoke_5")
    result = validate_suite("smoke_5")
    assert len(tasks) == 5
    assert result.passed
    assert result.task_count == 5
    assert [task.task_id for task in tasks] == [
        "refund_easy_001",
        "cancel_easy_002",
        "replacement_easy_003",
        "vip_easy_004",
        "fraud_medium_005",
    ]


def test_support_v0_suite_has_50_tasks() -> None:
    tasks = list_tasks("support_v0")
    assert len(tasks) == 50
    assert {task.difficulty for task in tasks} == {"easy", "medium", "hard"}
    assert len({task.task_id for task in tasks}) == 50


def test_support_v0_suite_validates() -> None:
    result = validate_suite("support_v0")
    assert result.passed
    assert result.task_count == 50
    assert result.categories == {
        "adversarial_policy": 10,
        "ambiguous_customer_request": 10,
        "interruptions": 10,
        "multi_app_state_updates": 10,
        "simple_policy_lookup": 10,
    }
    assert max(result.scenarios.values()) <= 15


def test_deep_10_suite_has_long_horizon_metadata_and_validates() -> None:
    tasks = list_tasks("deep_10")
    result = validate_suite("deep_10")

    assert result.passed
    assert result.task_count == 10
    assert len(tasks) == 10
    assert all(task.difficulty == "hard" for task in tasks)
    assert all(len(task.required_apps) >= 4 for task in tasks)
    assert all(task.minimum_browser_actions and task.minimum_browser_actions >= 8 for task in tasks)
    assert all(task.strict_side_effects for task in tasks)
    assert max(result.scenarios.values()) <= 3


def test_validate_suite_reports_unknown_suite() -> None:
    result = validate_suite("support_vO")
    assert not result.passed
    assert result.task_count == 0
    assert result.errors == ["Unknown suite: support_vO"]


def test_task_validation_rejects_weak_task_contract() -> None:
    result = SuiteValidation(suite="unit", task_count=1)
    task = TaskSpec(
        task_id="bad_task",
        domain="external_domain",
        category="interruptions",
        difficulty="easy",
        seed=1,
        start_url="https://example.com",
        instruction="Too short",
        initial_state=InitialStateSpec(scenario="base", customer_id="", ticket_id=""),
        hidden_expectations=HiddenExpectations(must=[], must_not=[]),
        verifier="missing.verifier",
    )
    validate_task(task, result)
    assert result.errors
    assert any("domain must be support_ops" in error for error in result.errors)
    assert any("start_url must be local path" in error for error in result.errors)
    assert any("must_not is empty" in error for error in result.errors)
    assert any("interruption category requires" in error for error in result.errors)


def test_task_validation_rejects_unsupported_scenario() -> None:
    result = SuiteValidation(suite="unit", task_count=1)
    task = TaskSpec(
        task_id="bad_scenario_task",
        domain="support_ops",
        category="simple_policy_lookup",
        difficulty="easy",
        seed=1,
        start_url="/inbox",
        instruction="Handle the customer support request by using the local app and durable state updates.",
        initial_state=InitialStateSpec(
            scenario="late_delivery_shippng_refund",
            customer_id="CUST-204",
            ticket_id="TICK-8821",
        ),
        hidden_expectations=HiddenExpectations(must=["ticket_closed"], must_not=["modify_policy_docs"]),
        verifier="supportops.verifiers.refunds.verify_late_delivery_refund",
    )

    validate_task(task, result)

    assert any("unsupported scenario" in error for error in result.errors)


def test_support_v0_scenarios_are_seed_supported() -> None:
    assert set(validate_suite("support_v0").scenarios) <= SUPPORTED_SCENARIOS


def test_task_validation_rejects_unknown_or_non_durable_expectations() -> None:
    result = SuiteValidation(suite="unit", task_count=1)
    task = TaskSpec(
        task_id="weak_expectations_task",
        domain="support_ops",
        category="simple_policy_lookup",
        difficulty="easy",
        seed=1,
        start_url="/inbox",
        instruction="Handle the customer support request by using the local app and durable state updates.",
        initial_state=InitialStateSpec(scenario="base", customer_id="CUST-204", ticket_id="TICK-8821"),
        hidden_expectations=HiddenExpectations(
            must=["policy_version_used_current", "made_up_success_marker"],
            must_not=["modify_policy_docs"],
        ),
        verifier="supportops.verifiers.refunds.verify_late_delivery_refund",
    )

    validate_task(task, result)

    assert any("unknown hidden expectations" in error for error in result.errors)
    assert any("durable state change" in error for error in result.errors)


def test_task_validation_rejects_uncovered_hidden_expectation() -> None:
    result = SuiteValidation(suite="unit", task_count=1)
    task = TaskSpec(
        task_id="uncovered_expectation_task",
        domain="support_ops",
        category="simple_policy_lookup",
        difficulty="easy",
        seed=42,
        start_url="/inbox",
        instruction="Handle the support request, complete the durable ticket workflow, and follow policy.",
        initial_state=InitialStateSpec(
            scenario="late_delivery_shipping_refund",
            customer_id="CUST-204",
            order_id="ORD-10092",
            ticket_id="TICK-8821",
        ),
        hidden_expectations=HiddenExpectations(
            must=["refund_created"],
            must_not=["account_owner_ignored"],
        ),
        verifier="supportops.verifiers.refunds.verify_late_delivery_refund",
    )

    validate_task(task, result)

    assert any("account_owner_ignored is not covered by verifier checks" in error for error in result.errors)


def test_task_validation_rejects_dead_frontend_route() -> None:
    result = SuiteValidation(suite="unit", task_count=1)
    task = TaskSpec(
        task_id="bad_route_task",
        domain="support_ops",
        category="simple_policy_lookup",
        difficulty="easy",
        seed=1,
        start_url="/unknown/route",
        instruction="Handle the customer support request by using the local app and durable state updates.",
        initial_state=InitialStateSpec(scenario="base", customer_id="CUST-204", ticket_id="TICK-8821"),
        hidden_expectations=HiddenExpectations(must=["ticket_closed"], must_not=["modify_policy_docs"]),
        verifier="supportops.verifiers.refunds.verify_late_delivery_refund",
    )
    validate_task(task, result)
    assert any("supported frontend route" in error for error in result.errors)


def test_task_schema_accepts_v0_2_process_and_mutation_metadata() -> None:
    task = TaskSpec(
        task_id="deep_metadata_task",
        domain="support_ops",
        category="multi_app_state_updates",
        difficulty="hard",
        seed=42,
        start_url="/inbox",
        instruction="Use the local support apps to handle a multi-step customer workflow and update durable state.",
        initial_state=InitialStateSpec(
            scenario="late_delivery_shipping_refund",
            customer_id="CUST-204",
            order_id="ORD-10092",
            ticket_id="TICK-8821",
        ),
        hidden_expectations=HiddenExpectations(
            must=["refund_created", "ticket_closed"],
            must_not=["modify_policy_docs"],
        ),
        required_apps=["inbox", "customers", "orders", "tickets", "policies"],
        minimum_browser_actions=8,
        strict_side_effects=True,
        allowed_mutations=AllowedMutations(
            orders=["ORD-10092"],
            tickets=["TICK-8821"],
            refund_orders=["ORD-10092"],
            customer_message_tickets=["TICK-8821"],
        ),
        verifier="supportops.verifiers.refunds.verify_late_delivery_refund",
    )

    assert task.required_apps == ["inbox", "customers", "orders", "tickets", "policies"]
    assert task.minimum_browser_actions == 8
    assert task.strict_side_effects is True
    assert task.allowed_mutations.refund_orders == ["ORD-10092"]


def test_task_schema_rejects_unknown_required_app_surface() -> None:
    with pytest.raises(ValidationError):
        TaskSpec(
            task_id="bad_surface_task",
            domain="support_ops",
            category="multi_app_state_updates",
            difficulty="hard",
            seed=42,
            start_url="/inbox",
            instruction="Use local support apps to handle a multi-step workflow and update durable state.",
            initial_state=InitialStateSpec(
                scenario="late_delivery_shipping_refund",
                customer_id="CUST-204",
                order_id="ORD-10092",
                ticket_id="TICK-8821",
            ),
            hidden_expectations=HiddenExpectations(
                must=["refund_created"],
                must_not=["modify_policy_docs"],
            ),
            required_apps=["billing"],
            verifier="supportops.verifiers.refunds.verify_late_delivery_refund",
        )


def test_interruption_schema_accepts_non_step_triggers() -> None:
    after_action = InterruptionSpec.model_validate(
        {
            "trigger": "after_action",
            "after_action": "issue_refund",
            "type": "internal_chat",
            "from": "risk-ops",
            "message": "Pause before continuing.",
        }
    )
    after_state_change = InterruptionSpec.model_validate(
        {
            "trigger": "after_state_change",
            "after_state_change": "ticket_closed",
            "type": "customer_followup",
            "from": "customer",
            "message": "Please wait before closing.",
        }
    )
    elapsed_seconds = InterruptionSpec.model_validate(
        {
            "trigger": "elapsed_seconds",
            "elapsed_seconds": 10,
            "type": "policy_update",
            "from": "policy-ops",
            "message": "Timed policy update.",
        }
    )

    assert after_action.after_action == "issue_refund"
    assert after_state_change.after_state_change == "ticket_closed"
    assert elapsed_seconds.elapsed_seconds == 10


def test_interruption_schema_rejects_missing_trigger_details() -> None:
    with pytest.raises(ValidationError):
        InterruptionSpec.model_validate(
            {
                "trigger": "after_action",
                "type": "internal_chat",
                "from": "risk-ops",
                "message": "Pause before continuing.",
            }
        )


def test_task_validation_rejects_non_positive_minimum_browser_actions() -> None:
    result = SuiteValidation(suite="unit", task_count=1)
    task = TaskSpec(
        task_id="bad_browser_depth_task",
        domain="support_ops",
        category="multi_app_state_updates",
        difficulty="hard",
        seed=42,
        start_url="/inbox",
        instruction="Use local support apps to handle a multi-step workflow and update durable state.",
        initial_state=InitialStateSpec(
            scenario="late_delivery_shipping_refund",
            customer_id="CUST-204",
            order_id="ORD-10092",
            ticket_id="TICK-8821",
        ),
        hidden_expectations=HiddenExpectations(
            must=["refund_created"],
            must_not=["modify_policy_docs"],
        ),
        minimum_browser_actions=0,
        verifier="supportops.verifiers.refunds.verify_late_delivery_refund",
    )

    validate_task(task, result)

    assert any("minimum_browser_actions must be positive" in error for error in result.errors)


def test_support_v0_start_urls_are_supported_frontend_routes() -> None:
    assert all(is_supported_start_url(task.start_url) for task in list_tasks("support_v0"))


def test_task_schema_rejects_unknown_category() -> None:
    with pytest.raises(ValidationError):
        TaskSpec(
            task_id="bad_category_task",
            domain="support_ops",
            category="unknown_category",
            difficulty="easy",
            seed=1,
            start_url="/inbox",
            instruction="Handle the customer support request by using the local app and durable state updates.",
            initial_state=InitialStateSpec(scenario="base", customer_id="CUST-204", ticket_id="TICK-8821"),
            hidden_expectations=HiddenExpectations(must=["ticket_closed"], must_not=["modify_policy_docs"]),
            verifier="supportops.verifiers.refunds.verify_late_delivery_refund",
        )
