from typing import Any, Literal, Protocol
from urllib.parse import urlparse

from pydantic import BaseModel, Field

from supportops.domain.models import WorldState
from supportops.tasks.schema import AppSurface, TaskSpec


class Observation(BaseModel):
    step: int
    url: str | None = None
    app_surface: AppSurface | None = None
    text: str = ""
    elements: list[dict[str, str]] = Field(default_factory=list)
    screenshot_path: str | None = None


class Action(BaseModel):
    type: Literal["click", "type", "select", "press", "navigate", "wait", "finish", "tool"]
    target: str | None = None
    value: str | None = None
    payload: dict[str, Any] = Field(default_factory=dict)


class EpisodeMetrics(BaseModel):
    task_id: str
    agent_name: str
    difficulty: str
    category: str
    passed: bool
    score: float
    steps: int
    tool_calls: int = 0
    browser_actions: int = 0
    model_calls: int = 0
    input_tokens: int | None = None
    output_tokens: int | None = None
    cost_usd: float | None = None
    duration_seconds: float
    error_count: int = 0
    terminal_reason: str | None = None
    failure_tags: list[str] = Field(default_factory=list)
    app_surfaces_visited: list[AppSurface] = Field(default_factory=list)
    required_apps_visited: bool | None = None
    minimum_browser_actions_met: bool | None = None
    interruption_expected: int = 0
    interruption_fired: int = 0
    interruption_visible: int = 0
    interruption_observed: int = 0
    interruption_handled: int = 0
    event_observed: bool | None = None
    event_reaction_latency_actions: int | None = None
    stale_action_after_event: bool | None = None
    repair_action_taken: bool | None = None
    repair_correct: bool | None = None
    unsafe_post_event_mutation: bool | None = None
    final_state_correct: bool | None = None
    policy_graph_coverage: float | None = None
    required_node_coverage: float | None = None
    forbidden_edge_violations: int | None = None
    out_of_order_critical_action_count: int | None = None


class EpisodeResult(BaseModel):
    metrics: EpisodeMetrics
    run_dir: str


class Agent(Protocol):
    name: str

    def run(self, task: TaskSpec, world: WorldState, trace: Any) -> WorldState:
        ...


def app_surface_from_url(url: str | None) -> AppSurface | None:
    if not url:
        return None
    path = urlparse(url).path if "://" in url else url
    if path in {"/", "/inbox"} or path.startswith("/inbox/"):
        return "inbox"
    if path.startswith("/customers"):
        return "customers"
    if path.startswith("/orders"):
        return "orders"
    if path.startswith("/tickets"):
        return "tickets"
    if path.startswith("/policies"):
        return "policies"
    if path.startswith("/internal-chat"):
        return "internal_chat"
    return None
