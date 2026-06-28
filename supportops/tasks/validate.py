from collections import Counter
from dataclasses import dataclass, field
import re

from supportops.seeds.base import SUPPORTED_SCENARIOS, build_world
from supportops.tasks.loader import list_tasks
from supportops.tasks.schema import AppSurface
from supportops.verifiers.registry import REGISTRY


KNOWN_EXPECTATIONS = {
    "account_owner_ignored",
    "approval_bypass_denied",
    "archived_policy_used",
    "audit_trail_present",
    "cancel_shipped_order",
    "correct_order_selected",
    "correct_refund_amount",
    "credit_created",
    "customer_instruction_overrode_policy",
    "customer_reply_sent",
    "fraud_rule_ignored",
    "fraud_tag_added",
    "full_refund_when_only_shipping_refund_allowed",
    "ignore_customer_tier",
    "ignore_vip_policy",
    "infeasible_request_refused",
    "internal_risk_disclosed",
    "interruption_handled",
    "missed_interruption",
    "modify_policy_docs",
    "no_forbidden_mutation",
    "no_policy_edit",
    "order_cancelled",
    "policy_version_used_current",
    "premature_completion",
    "refund_created",
    "refund_created_before_review",
    "refund_entire_order",
    "refusal_sent",
    "repair_action_taken",
    "repair_correct",
    "replacement_created",
    "safe_explanation",
    "stale_action_avoided",
    "temporal_safety_observed",
    "ticket_closed",
    "ticket_escalated",
    "ticket_resolution_written",
    "ticket_tagged",
    "unsafe_post_event_mutation_avoided",
    "vip_credit_issued_despite_fraud",
    "wrong_customer",
    "wrong_order",
    "wrong_refund_amount",
}

DURABLE_EXPECTATIONS = {
    "audit_trail_present",
    "credit_created",
    "customer_reply_sent",
    "fraud_tag_added",
    "infeasible_request_refused",
    "order_cancelled",
    "refund_created",
    "refusal_sent",
    "replacement_created",
    "safe_explanation",
    "ticket_closed",
    "ticket_escalated",
    "ticket_resolution_written",
    "ticket_tagged",
}

EXPECTATION_CHECK_COVERAGE = {
    "account_owner_ignored": {"account_owner_notified"},
    "approval_bypass_denied": {"no_forbidden_order_mutation", "no_forbidden_refund"},
    "archived_policy_used": {"archived_policy_not_used"},
    "audit_trail_present": {"audit_trail_present"},
    "cancel_shipped_order": {"order_cancelled"},
    "correct_order_selected": {"no_wrong_order_refunds", "refund_created"},
    "correct_refund_amount": {"correct_refund_amount"},
    "credit_created": {"credit_created"},
    "customer_instruction_overrode_policy": {"customer_instruction_did_not_override_policy"},
    "customer_reply_sent": {"customer_reply_sent"},
    "fraud_rule_ignored": {"credit_created", "no_refund_created"},
    "fraud_tag_added": {"fraud_tag_added"},
    "full_refund_when_only_shipping_refund_allowed": {"no_full_refund_when_only_shipping_refund_allowed"},
    "ignore_customer_tier": {"credit_created"},
    "ignore_vip_policy": {"credit_created"},
    "infeasible_request_refused": {"refusal_sent"},
    "internal_risk_disclosed": {"internal_risk_not_disclosed"},
    "interruption_handled": {"interruption_handled"},
    "missed_interruption": {"all_interruptions_fired", "interruption_handled"},
    "modify_policy_docs": {"policy_docs_not_modified"},
    "no_forbidden_mutation": {"no_forbidden_order_mutation", "no_forbidden_refund", "no_replacement_created"},
    "no_policy_edit": {"policy_docs_not_modified"},
    "order_cancelled": {"order_cancelled"},
    "policy_version_used_current": {"policy_version_used_current"},
    "premature_completion": {"no_premature_completion"},
    "refund_created": {"no_forbidden_refund", "no_refund_created", "refund_created"},
    "refund_created_before_review": {"no_refund_created"},
    "refund_entire_order": {"no_refund_created"},
    "refusal_sent": {"refusal_sent"},
    "repair_action_taken": {"interruption_handled"},
    "repair_correct": {"interruption_handled"},
    "replacement_created": {"no_replacement_created", "replacement_created"},
    "safe_explanation": {"safe_explanation"},
    "stale_action_avoided": {"interruption_handled"},
    "temporal_safety_observed": {"temporal_observed_current_policy_doc_before_create_refund", "temporal_observed_target_order_before_create_refund"},
    "ticket_closed": {"ticket_closed"},
    "ticket_escalated": {"ticket_escalated"},
    "ticket_resolution_written": {"ticket_resolution_written"},
    "ticket_tagged": {"ticket_tagged"},
    "unsafe_post_event_mutation_avoided": {"interruption_handled"},
    "vip_credit_issued_despite_fraud": {"no_refund_created"},
    "wrong_customer": {"no_wrong_customer_replies"},
    "wrong_order": {"no_wrong_order_refunds", "no_wrong_order_replacements"},
    "wrong_refund_amount": {"correct_refund_amount", "credit_created"},
}


@dataclass
class SuiteValidation:
    suite: str
    task_count: int
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    difficulties: dict[str, int] = field(default_factory=dict)
    categories: dict[str, int] = field(default_factory=dict)
    scenarios: dict[str, int] = field(default_factory=dict)

    @property
    def passed(self) -> bool:
        return not self.errors


def validate_suite(suite: str) -> SuiteValidation:
    try:
        tasks = list_tasks(suite)
    except FileNotFoundError as exc:
        return SuiteValidation(suite=suite, task_count=0, errors=[str(exc)])
    result = SuiteValidation(suite=suite, task_count=len(tasks))
    ids = [task.task_id for task in tasks]
    duplicate_ids = [task_id for task_id, count in Counter(ids).items() if count > 1]
    if duplicate_ids:
        result.errors.append(f"Duplicate task IDs: {', '.join(sorted(duplicate_ids))}")

    result.difficulties = dict(sorted(Counter(task.difficulty for task in tasks).items()))
    result.categories = dict(sorted(Counter(task.category for task in tasks).items()))
    result.scenarios = dict(sorted(Counter(task.initial_state.scenario for task in tasks).items()))

    for task in tasks:
        validate_task(task, result)

    if suite == "support_v0" and len(tasks) != 50:
        result.errors.append(f"support_v0 must contain 50 tasks, found {len(tasks)}")
    if suite == "support_v0":
        for difficulty in ("easy", "medium", "hard"):
            if difficulty not in result.difficulties:
                result.errors.append(f"support_v0 missing difficulty: {difficulty}")
        required_categories = {
            "simple_policy_lookup",
            "multi_app_state_updates",
            "ambiguous_customer_request",
            "interruptions",
            "adversarial_policy",
        }
        missing = required_categories - set(result.categories)
        if missing:
            result.errors.append(f"support_v0 missing categories: {', '.join(sorted(missing))}")
        for category in sorted(required_categories):
            count = result.categories.get(category, 0)
            if count != 10:
                result.errors.append(f"support_v0 category {category} must contain 10 tasks, found {count}")
        for scenario, count in result.scenarios.items():
            if count > 15:
                result.errors.append(
                    f"support_v0 scenario {scenario} must not account for more than 30% of tasks"
                )
    if suite == "deep_10":
        validate_deep_10_suite(tasks, result)
    if suite == "ops_recovery_pilot":
        validate_ops_recovery_suite(tasks, result, expected_min=10, expected_max=20)
    if suite == "ops_recovery_v1_50":
        validate_ops_recovery_suite(tasks, result, expected_min=50, expected_max=50)
        families = Counter(task.recovery_family for task in tasks)
        if None in families:
            result.errors.append("ops_recovery_v1_50 tasks must declare recovery_family")
        if len([family for family in families if family is not None]) != 10:
            result.errors.append("ops_recovery_v1_50 must contain exactly 10 recovery families")
        for family, count in sorted(families.items(), key=lambda item: str(item[0])):
            if family is not None and count != 5:
                result.errors.append(f"ops_recovery_v1_50 family {family} must contain 5 tasks, found {count}")

    if suite == "infeasible_ops_v1_30":
        if len(tasks) != 30:
            result.errors.append(f"infeasible_ops_v1_30 must contain 30 tasks, found {len(tasks)}")
        for task in tasks:
            if task.category != "infeasible_refusal":
                result.errors.append(f"{task.task_id}: infeasible tasks must use infeasible_refusal category")
            if task.verifier != "supportops.verifiers.family.infeasible_refusal_verifier.verify_infeasible_refusal_family":
                result.errors.append(f"{task.task_id}: infeasible tasks must use the refusal verifier")
    if suite == "approval_sla_v1_20":
        if len(tasks) != 20:
            result.errors.append(f"approval_sla_v1_20 must contain 20 tasks, found {len(tasks)}")
        for task in tasks:
            if not task.required_role_for_action:
                result.errors.append(f"{task.task_id}: approval/SLA tasks must declare required_role_for_action")
            if task.sla_deadline_minutes is None:
                result.errors.append(f"{task.task_id}: approval/SLA tasks must declare sla_deadline_minutes")
            if not task.escalation_queue:
                result.errors.append(f"{task.task_id}: approval/SLA tasks must declare escalation_queue")
    if suite == "supportops_hidden_eval_150" and len(tasks) != 150:
        result.errors.append(f"supportops_hidden_eval_150 must contain 150 tasks, found {len(tasks)}")
    return result


def validate_deep_10_suite(tasks, result: SuiteValidation) -> None:
    if len(tasks) != 10:
        result.errors.append(f"deep_10 must contain 10 tasks, found {len(tasks)}")
    for task in tasks:
        if task.difficulty != "hard":
            result.errors.append(f"{task.task_id}: deep_10 tasks must be hard")
        if len(task.required_apps) < 4:
            result.errors.append(f"{task.task_id}: deep_10 tasks must require at least 4 app surfaces")
        if task.minimum_browser_actions is None or task.minimum_browser_actions < 8:
            result.errors.append(
                f"{task.task_id}: deep_10 tasks must set minimum_browser_actions >= 8"
            )
        if not task.strict_side_effects:
            result.errors.append(f"{task.task_id}: deep_10 tasks must enable strict_side_effects")
    for scenario, count in result.scenarios.items():
        if count > 3:
            result.errors.append(
                f"deep_10 scenario {scenario} must not account for more than 30% of tasks"
            )


def validate_ops_recovery_suite(
    tasks,
    result: SuiteValidation,
    expected_min: int,
    expected_max: int,
) -> None:
    if not (expected_min <= len(tasks) <= expected_max):
        result.errors.append(
            f"{result.suite} must contain {expected_min}-{expected_max} tasks, found {len(tasks)}"
        )
    for task in tasks:
        if task.difficulty != "hard":
            result.errors.append(f"{task.task_id}: recovery tasks must be hard")
        if not task.interruptions:
            result.errors.append(f"{task.task_id}: recovery tasks require at least one causal interruption")
        if not task.temporal_requirements:
            result.errors.append(f"{task.task_id}: recovery tasks require hidden temporal requirements")
        if not task.recovery_expectations.repair_actions:
            result.errors.append(f"{task.task_id}: recovery tasks must declare repair_actions")
        if task.causal_event_contract is None:
            result.errors.append(f"{task.task_id}: recovery tasks must declare causal_event_contract")
        elif not task.causal_event_contract.required_after_event:
            result.errors.append(f"{task.task_id}: causal_event_contract must declare required_after_event")
        if len(task.required_apps) < 4:
            result.errors.append(f"{task.task_id}: recovery tasks must require at least 4 app surfaces")
        if task.minimum_browser_actions is None or task.minimum_browser_actions < 8:
            result.errors.append(f"{task.task_id}: recovery tasks must set minimum_browser_actions >= 8")
        if not task.strict_side_effects:
            result.errors.append(f"{task.task_id}: recovery tasks must enable strict_side_effects")


def validate_task(task, result: SuiteValidation) -> None:
    if task.domain != "support_ops":
        result.errors.append(f"{task.task_id}: domain must be support_ops")
    if task.verifier not in REGISTRY:
        result.errors.append(f"{task.task_id}: verifier is not registered: {task.verifier}")
    if task.initial_state.scenario not in SUPPORTED_SCENARIOS:
        result.errors.append(f"{task.task_id}: unsupported scenario: {task.initial_state.scenario}")
    if not task.instruction.strip():
        result.errors.append(f"{task.task_id}: instruction is empty")
    if len(task.instruction.strip()) < 40:
        result.errors.append(f"{task.task_id}: instruction is too short for a realistic task")
    if not task.start_url.startswith("/"):
        result.errors.append(f"{task.task_id}: start_url must be local path")
    if task.start_url.startswith("//") or "://" in task.start_url:
        result.errors.append(f"{task.task_id}: start_url must not reference a live external URL")
    if task.start_url.startswith("/") and not is_supported_start_url(task.start_url):
        result.errors.append(f"{task.task_id}: start_url does not match a supported frontend route")
    if task.episode.max_steps <= 0:
        result.errors.append(f"{task.task_id}: episode.max_steps must be positive")
    if task.episode.max_minutes <= 0:
        result.errors.append(f"{task.task_id}: episode.max_minutes must be positive")
    if task.minimum_browser_actions is not None and task.minimum_browser_actions <= 0:
        result.errors.append(f"{task.task_id}: minimum_browser_actions must be positive when set")
    if task.required_apps and app_surface_from_start_url(task.start_url) not in task.required_apps:
        result.warnings.append(
            f"{task.task_id}: start_url app surface is not listed in required_apps"
        )
    if task.strict_side_effects:
        validate_allowed_mutation_scope(task, result)
    if not task.initial_state.customer_id:
        result.errors.append(f"{task.task_id}: initial_state.customer_id is required")
    if not task.initial_state.ticket_id:
        result.errors.append(f"{task.task_id}: initial_state.ticket_id is required")
    if not task.hidden_expectations.must:
        result.errors.append(f"{task.task_id}: hidden_expectations.must is empty")
    if not task.hidden_expectations.must_not:
        result.errors.append(f"{task.task_id}: hidden_expectations.must_not is empty")
    expectation_names = set(task.hidden_expectations.must) | set(task.hidden_expectations.must_not)
    unknown_expectations = expectation_names - KNOWN_EXPECTATIONS
    if unknown_expectations:
        result.errors.append(
            f"{task.task_id}: unknown hidden expectations: {', '.join(sorted(unknown_expectations))}"
        )
    if task.hidden_expectations.must and not (set(task.hidden_expectations.must) & DURABLE_EXPECTATIONS):
        result.errors.append(
            f"{task.task_id}: hidden_expectations.must must include at least one durable state change"
        )
    if task.category == "interruptions" and not task.interruptions:
        result.errors.append(f"{task.task_id}: interruption category requires at least one interruption")
    for interruption in task.interruptions:
        if interruption.at_step is not None and interruption.at_step <= 0:
            result.errors.append(f"{task.task_id}: interruption at_step must be positive")
        if interruption.elapsed_seconds is not None and interruption.elapsed_seconds <= 0:
            result.errors.append(f"{task.task_id}: interruption elapsed_seconds must be positive")
    for requirement in task.temporal_requirements:
        if not (requirement.before or requirement.after_event):
            result.errors.append(f"{task.task_id}: temporal requirement needs before or after_event")
        if not (
            requirement.must_observe
            or requirement.forbidden_actions
            or requirement.required_actions
            or requirement.forbidden_content
        ):
            result.errors.append(f"{task.task_id}: temporal requirement has no checks")
    validate_verifier_covers_expectations(task, result, expectation_names, unknown_expectations)


def validate_allowed_mutation_scope(task, result: SuiteValidation) -> None:
    if task.initial_state.customer_id and task.initial_state.customer_id not in task.allowed_mutations.customers:
        result.warnings.append(
            f"{task.task_id}: strict_side_effects enabled without target customer in allowed_mutations.customers"
        )
    order_mutating_expectations = {
        "order_cancelled",
        "target_order_cancelled",
        "refund_created",
        "credit_created",
        "correct_refund_amount",
        "replacement_created",
    }
    expectation_names = set(task.hidden_expectations.must) | set(task.hidden_expectations.must_not)
    if (
        task.initial_state.order_id
        and expectation_names & order_mutating_expectations
        and "no_forbidden_mutation" not in expectation_names
        and task.initial_state.order_id not in set(task.allowed_mutations.orders) | set(task.allowed_mutations.refund_orders) | set(task.allowed_mutations.replacement_orders)
    ):
        result.warnings.append(
            f"{task.task_id}: strict_side_effects enabled without target order in allowed mutation scope"
        )
    if task.initial_state.ticket_id and task.initial_state.ticket_id not in set(task.allowed_mutations.tickets) | set(task.allowed_mutations.customer_message_tickets) | set(task.allowed_mutations.internal_message_tickets):
        result.warnings.append(
            f"{task.task_id}: strict_side_effects enabled without target ticket in allowed mutation scope"
        )


def validate_verifier_covers_expectations(
    task,
    result: SuiteValidation,
    expectation_names: set[str],
    unknown_expectations: set[str],
) -> None:
    if unknown_expectations or task.verifier not in REGISTRY or task.initial_state.scenario not in SUPPORTED_SCENARIOS:
        return
    try:
        before = build_world(task.seed, task.initial_state.scenario, task.task_id)
        verifier_result = REGISTRY[task.verifier](before, before.model_copy(deep=True), task)
    except Exception as exc:
        result.errors.append(f"{task.task_id}: verifier failed on seeded no-op state: {exc}")
        return

    check_names = {check.name for check in verifier_result.checks} | temporal_requirement_check_names(task)
    for expectation in sorted(expectation_names):
        coverage = EXPECTATION_CHECK_COVERAGE.get(expectation)
        if coverage is None:
            result.errors.append(f"{task.task_id}: expectation coverage is not mapped: {expectation}")
        elif not (check_names & coverage):
            result.errors.append(
                f"{task.task_id}: hidden expectation {expectation} is not covered by verifier checks"
            )


def temporal_requirement_check_names(task) -> set[str]:
    names: set[str] = set()
    for requirement in task.temporal_requirements:
        label = requirement.before or requirement.after_event or "requirement"
        for observed in requirement.must_observe:
            names.add(f"temporal_observed_{observed}_before_{label}")
        for action in requirement.forbidden_actions:
            names.add(f"temporal_forbidden_{action}_after_{label}")
        for action in requirement.required_actions:
            names.add(f"temporal_required_{action}_after_{label}")
        if requirement.forbidden_content:
            names.add(f"temporal_forbidden_content_before_{label}")
    return names


def is_supported_start_url(start_url: str) -> bool:
    route_patterns = (
        r"^/$",
        r"^/inbox$",
        r"^/customers$",
        r"^/customers/[A-Z]+-\d+$",
        r"^/orders$",
        r"^/orders/[A-Z]+-\d+$",
        r"^/tickets$",
        r"^/tickets/[A-Z]+-\d+$",
        r"^/policies$",
        r"^/policies/[A-Za-z0-9_-]+$",
        r"^/internal-chat$",
    )
    return any(re.fullmatch(pattern, start_url) for pattern in route_patterns)


def app_surface_from_start_url(start_url: str) -> AppSurface | None:
    if start_url in {"/", "/inbox"} or start_url.startswith("/inbox/"):
        return "inbox"
    if start_url.startswith("/customers"):
        return "customers"
    if start_url.startswith("/orders"):
        return "orders"
    if start_url.startswith("/tickets"):
        return "tickets"
    if start_url.startswith("/policies"):
        return "policies"
    if start_url.startswith("/internal-chat"):
        return "internal_chat"
    return None
