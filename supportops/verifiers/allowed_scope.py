from dataclasses import dataclass

from supportops.tasks.schema import AllowedMutations, TaskSpec


@dataclass(frozen=True)
class ScopeDecision:
    scope: AllowedMutations
    explicit: bool


def has_explicit_allowed_scope(scope: AllowedMutations) -> bool:
    return any(
        (
            scope.customers,
            scope.orders,
            scope.tickets,
            scope.policies,
            scope.risk_flags,
            scope.internal_notes,
            scope.refund_orders,
            scope.replacement_orders,
            scope.customer_message_tickets,
            scope.internal_message_tickets,
            scope.task_state is False,
        )
    )


def effective_allowed_scope(task: TaskSpec) -> ScopeDecision:
    explicit = has_explicit_allowed_scope(task.allowed_mutations)
    if explicit:
        return ScopeDecision(scope=task.allowed_mutations, explicit=True)

    customer_id = task.initial_state.customer_id
    order_id = task.initial_state.order_id
    ticket_id = task.initial_state.ticket_id
    must = set(task.hidden_expectations.must)
    must_not = set(task.hidden_expectations.must_not)
    scenario = task.initial_state.scenario

    scope = AllowedMutations(
        customers=[customer_id] if customer_id else [],
        orders=[order_id] if order_id and ("order_cancelled" in must or "target_order_cancelled" in must) else [],
        tickets=[ticket_id] if ticket_id else [],
        policies=[f"policy_update_{task.seed - 3000:03d}"] if any(item.type == "policy_update" for item in task.interruptions) else [],
        risk_flags=["FLAG-004"] if any(item.type == "new_risk_flag" for item in task.interruptions) else [],
        refund_orders=[order_id]
        if order_id
        and (
            "refund_created" in must
            or "credit_created" in must
            or "correct_refund_amount" in must
            or "refund_created_before_review" in must_not
        )
        else [],
        replacement_orders=[order_id] if order_id and "replacement_created" in must else [],
        customer_message_tickets=[ticket_id] if ticket_id and "customer_reply_sent" in must else [],
        internal_message_tickets=[
            ticket_id
        ]
        if ticket_id
        and (
            "account_owner_notified" in must
            or "account_owner_ignored" in must_not
            or "ticket_escalated" in must
            or "fraud_tag_added" in must
            or "escalation_created" in must
        )
        else [],
    )
    if scenario in {"vip_courtesy_credit", "enterprise_contract_exception"} and ticket_id:
        scope.internal_message_tickets = sorted(set(scope.internal_message_tickets + [ticket_id]))
    return ScopeDecision(scope=scope, explicit=False)
