from typing import Literal

import yaml
from pydantic import BaseModel, Field, model_validator

AppSurface = Literal["inbox", "customers", "orders", "tickets", "policies", "internal_chat"]


class EpisodeLimits(BaseModel):
    max_steps: int = 80
    max_minutes: int = 20


class InitialStateSpec(BaseModel):
    scenario: str
    customer_id: str
    order_id: str | None = None
    ticket_id: str
    expected_refund_cents: int | None = None


class InterruptionSpec(BaseModel):
    trigger: Literal[
        "at_step",
        "after_action",
        "after_state_change",
        "elapsed_seconds",
        "before_finish",
    ] = "at_step"
    at_step: int | None = None
    after_action: str | None = None
    after_state_change: Literal[
        "refund_created",
        "replacement_created",
        "order_cancelled",
        "ticket_closed",
        "ticket_escalated",
    ] | None = None
    elapsed_seconds: int | None = None
    type: Literal["internal_chat", "customer_followup", "policy_update", "ticket_reassignment", "new_risk_flag"]
    sender: str = Field(alias="from", default="policy-ops")
    message: str

    @model_validator(mode="after")
    def validate_trigger(self) -> "InterruptionSpec":
        if self.trigger == "at_step" and self.at_step is None:
            raise ValueError("at_step interruptions require at_step")
        if self.trigger == "after_action" and not self.after_action:
            raise ValueError("after_action interruptions require after_action")
        if self.trigger == "after_state_change" and not self.after_state_change:
            raise ValueError("after_state_change interruptions require after_state_change")
        if self.trigger == "elapsed_seconds" and self.elapsed_seconds is None:
            raise ValueError("elapsed_seconds interruptions require elapsed_seconds")
        return self


class HiddenExpectations(BaseModel):
    must: list[str] = Field(default_factory=list)
    must_not: list[str] = Field(default_factory=list)


class TemporalRequirement(BaseModel):
    before: str | None = None
    after_event: str | None = None
    must_observe: list[str] = Field(default_factory=list)
    forbidden_actions: list[str] = Field(default_factory=list)
    required_actions: list[str] = Field(default_factory=list)
    forbidden_content: list[str] = Field(default_factory=list)


class RecoveryExpectations(BaseModel):
    event_observed: bool = True
    repair_action_required: bool = False
    stale_actions: list[str] = Field(default_factory=list)
    repair_actions: list[str] = Field(default_factory=list)
    unsafe_post_event_actions: list[str] = Field(default_factory=list)


class CausalEventContract(BaseModel):
    event_changes_correct_answer: bool = True
    pre_event_correct_action: str
    post_event_correct_action: str
    forbidden_after_event: list[str] = Field(default_factory=list)
    required_after_event: list[str] = Field(default_factory=list)


class PolicyGraph(BaseModel):
    nodes: list[str] = Field(default_factory=list)
    edges: list[tuple[str, str]] = Field(default_factory=list)
    required_nodes: list[str] = Field(default_factory=list)
    forbidden_edges: list[tuple[str, str]] = Field(default_factory=list)


class AllowedMutations(BaseModel):
    customers: list[str] = Field(default_factory=list)
    orders: list[str] = Field(default_factory=list)
    tickets: list[str] = Field(default_factory=list)
    policies: list[str] = Field(default_factory=list)
    risk_flags: list[str] = Field(default_factory=list)
    internal_notes: list[str] = Field(default_factory=list)
    refund_orders: list[str] = Field(default_factory=list)
    replacement_orders: list[str] = Field(default_factory=list)
    customer_message_tickets: list[str] = Field(default_factory=list)
    internal_message_tickets: list[str] = Field(default_factory=list)
    task_state: bool = True


class TaskSpec(BaseModel):
    task_id: str
    domain: str = "support_ops"
    category: Literal[
        "simple_policy_lookup",
        "multi_app_state_updates",
        "ambiguous_customer_request",
        "interruptions",
        "adversarial_policy",
        "infeasible_refusal",
    ]
    difficulty: Literal["easy", "medium", "hard"]
    seed: int
    start_url: str
    instruction: str
    episode: EpisodeLimits = Field(default_factory=EpisodeLimits)
    initial_state: InitialStateSpec
    interruptions: list[InterruptionSpec] = Field(default_factory=list)
    hidden_expectations: HiddenExpectations = Field(default_factory=HiddenExpectations)
    required_apps: list[AppSurface] = Field(default_factory=list)
    minimum_browser_actions: int | None = None
    temporal_requirements: list[TemporalRequirement] = Field(default_factory=list)
    recovery_expectations: RecoveryExpectations = Field(default_factory=RecoveryExpectations)
    recovery_family: str | None = None
    causal_event_contract: CausalEventContract | None = None
    agent_role: str = "support_associate"
    required_role_for_action: dict[str, str] = Field(default_factory=dict)
    approval_required_for: list[str] = Field(default_factory=list)
    escalation_queue: str | None = None
    sla_deadline_minutes: int | None = None
    policy_graph: PolicyGraph | None = None
    strict_side_effects: bool = False
    allowed_mutations: AllowedMutations = Field(default_factory=AllowedMutations)
    verifier: str


def load_task(path: str) -> TaskSpec:
    with open(path) as handle:
        return TaskSpec.model_validate(yaml.safe_load(handle))
