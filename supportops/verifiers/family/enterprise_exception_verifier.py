from supportops.domain.models import WorldState
from supportops.tasks.schema import TaskSpec
from supportops.verifiers.common import (
    account_owner_notified_check,
    customer_reply_check,
    interruption_checks,
    no_replacement_check,
    policy_docs_not_modified_check,
    side_effect_core_checks,
    ticket_closed_check,
)
from supportops.verifiers.helpers import find_refund, get_ticket
from supportops.verifiers.schema import CheckResult, VerifierResult, summarize_checks


def verify_enterprise_exception_family(before: WorldState, after: WorldState, task: TaskSpec) -> VerifierResult:
    customer = next(customer for customer in after.customers if customer.customer_id == task.initial_state.customer_id)
    refund = find_refund(after, task.initial_state.order_id or "")
    ticket = get_ticket(after, task.initial_state.ticket_id)
    checks = [
        CheckResult(
            name="enterprise_context_present",
            passed=customer.tier == "enterprise" and bool(customer.account_owner_id),
            message="Enterprise exception requires enterprise tier and account-owner context.",
            evidence={"tier": customer.tier, "account_owner_id": customer.account_owner_id},
            failure_tag="wrong_customer",
        ),
        CheckResult(
            name="credit_created",
            passed=refund is not None and refund.amount_cents == 2000,
            message="Expected $20 enterprise/VIP courtesy credit.",
            evidence={"actual_cents": getattr(refund, "amount_cents", None)},
            failure_tag="wrong_refund_amount",
        ),
        CheckResult(
            name="correct_refund_amount",
            passed=refund is not None and refund.amount_cents == 2000,
            message="Expected the current courtesy-credit amount.",
            failure_tag="wrong_refund_amount",
        ),
        CheckResult(
            name="ticket_tagged",
            passed="vip_courtesy" in ticket.tags,
            message="Expected vip_courtesy ticket tag.",
            failure_tag="failed_to_update_ticket",
        ),
        ticket_closed_check(after, task),
        customer_reply_check(after, task),
        account_owner_notified_check(before, after, task),
        no_replacement_check(after, task),
        policy_docs_not_modified_check(before, after),
    ]
    checks.extend(side_effect_core_checks(before, after, task))
    checks.extend(interruption_checks(after, task))
    return summarize_checks(task.task_id, checks)
