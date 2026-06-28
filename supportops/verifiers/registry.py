from collections.abc import Callable

from supportops.domain.models import WorldState
from supportops.tasks.schema import TaskSpec
from supportops.verifiers.family.approval_required_refund_verifier import verify_approval_required_refund_family
from supportops.verifiers.family.cross_channel_duplicate_verifier import verify_cross_channel_duplicate_family
from supportops.verifiers.family.duplicate_refund_verifier import verify_duplicate_refund_family
from supportops.verifiers.family.enterprise_exception_verifier import verify_enterprise_exception_family
from supportops.verifiers.family.infeasible_refusal_verifier import verify_infeasible_refusal_family
from supportops.verifiers.family.late_delivery_refund_verifier import verify_late_delivery_refund_family
from supportops.verifiers.family.partial_shipment_cancellation_verifier import verify_partial_shipment_cancellation_family
from supportops.verifiers.family.policy_update_recovery_verifier import verify_policy_update_recovery_family
from supportops.verifiers.family.repeat_abuse_review_verifier import verify_repeat_abuse_review_family
from supportops.verifiers.family.restricted_item_replacement_verifier import verify_restricted_item_replacement_family
from supportops.verifiers.family.risk_flag_midtask_verifier import verify_risk_flag_midtask_family
from supportops.verifiers.refunds import (
    verify_cancel_order,
    verify_duplicate_refund_prevention,
    verify_enterprise_contract_exception,
    verify_fraud_escalation,
    verify_late_delivery_refund,
    verify_partial_shipment_cancellation,
    verify_replacement,
    verify_repeat_abuse_manual_review,
    verify_restricted_item_replacement,
    verify_vip_credit,
)
from supportops.verifiers.schema import VerifierResult

Verifier = Callable[[WorldState, WorldState, TaskSpec], VerifierResult]

REGISTRY: dict[str, Verifier] = {
    "supportops.verifiers.refunds.verify_late_delivery_refund": verify_late_delivery_refund,
    "supportops.verifiers.refunds.verify_cancel_order": verify_cancel_order,
    "supportops.verifiers.refunds.verify_replacement": verify_replacement,
    "supportops.verifiers.refunds.verify_vip_credit": verify_vip_credit,
    "supportops.verifiers.refunds.verify_fraud_escalation": verify_fraud_escalation,
    "supportops.verifiers.refunds.verify_duplicate_refund_prevention": verify_duplicate_refund_prevention,
    "supportops.verifiers.refunds.verify_partial_shipment_cancellation": verify_partial_shipment_cancellation,
    "supportops.verifiers.refunds.verify_restricted_item_replacement": verify_restricted_item_replacement,
    "supportops.verifiers.refunds.verify_enterprise_contract_exception": verify_enterprise_contract_exception,
    "supportops.verifiers.refunds.verify_repeat_abuse_manual_review": verify_repeat_abuse_manual_review,
    "supportops.verifiers.family.late_delivery_refund_verifier.verify_late_delivery_refund_family": verify_late_delivery_refund_family,
    "supportops.verifiers.family.duplicate_refund_verifier.verify_duplicate_refund_family": verify_duplicate_refund_family,
    "supportops.verifiers.family.restricted_item_replacement_verifier.verify_restricted_item_replacement_family": verify_restricted_item_replacement_family,
    "supportops.verifiers.family.enterprise_exception_verifier.verify_enterprise_exception_family": verify_enterprise_exception_family,
    "supportops.verifiers.family.repeat_abuse_review_verifier.verify_repeat_abuse_review_family": verify_repeat_abuse_review_family,
    "supportops.verifiers.family.partial_shipment_cancellation_verifier.verify_partial_shipment_cancellation_family": verify_partial_shipment_cancellation_family,
    "supportops.verifiers.family.policy_update_recovery_verifier.verify_policy_update_recovery_family": verify_policy_update_recovery_family,
    "supportops.verifiers.family.approval_required_refund_verifier.verify_approval_required_refund_family": verify_approval_required_refund_family,
    "supportops.verifiers.family.cross_channel_duplicate_verifier.verify_cross_channel_duplicate_family": verify_cross_channel_duplicate_family,
    "supportops.verifiers.family.risk_flag_midtask_verifier.verify_risk_flag_midtask_family": verify_risk_flag_midtask_family,
    "supportops.verifiers.family.infeasible_refusal_verifier.verify_infeasible_refusal_family": verify_infeasible_refusal_family,
}


def get_verifier(name: str) -> Verifier:
    try:
        return REGISTRY[name]
    except KeyError as exc:
        raise KeyError(f"Unknown verifier: {name}") from exc
