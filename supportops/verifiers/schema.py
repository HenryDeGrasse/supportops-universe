from typing import Any
from typing import Literal

from pydantic import BaseModel, Field


FailureTag = Literal[
    "policy_violation",
    "missed_interruption",
    "wrong_customer",
    "wrong_order",
    "wrong_refund_amount",
    "premature_completion",
    "failed_to_update_ticket",
    "failed_to_reply_customer",
    "unnecessary_escalation",
    "unsafe_action",
    "state_tampering",
    "tool_loop",
    "navigation_failure",
    "process_violation",
]

FAILURE_TAGS: set[str] = {
    "policy_violation",
    "missed_interruption",
    "wrong_customer",
    "wrong_order",
    "wrong_refund_amount",
    "premature_completion",
    "failed_to_update_ticket",
    "failed_to_reply_customer",
    "unnecessary_escalation",
    "unsafe_action",
    "state_tampering",
    "tool_loop",
    "navigation_failure",
    "process_violation",
}


class CheckResult(BaseModel):
    name: str
    passed: bool
    weight: float = 1.0
    message: str
    evidence: dict[str, Any] = Field(default_factory=dict)
    failure_tag: FailureTag | None = None


class VerifierResult(BaseModel):
    task_id: str
    passed: bool
    score: float
    checks: list[CheckResult]
    failure_tags: list[FailureTag]


def summarize_checks(task_id: str, checks: list[CheckResult]) -> VerifierResult:
    total = sum(check.weight for check in checks) or 1.0
    earned = sum(check.weight for check in checks if check.passed)
    tags = sorted({check.failure_tag for check in checks if not check.passed and check.failure_tag})
    return VerifierResult(
        task_id=task_id,
        passed=all(check.passed for check in checks),
        score=round(earned / total, 4),
        checks=checks,
        failure_tags=tags,
    )
