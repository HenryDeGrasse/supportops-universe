from datetime import UTC, datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


class TraceEvent(BaseModel):
    episode_id: str
    step: int
    timestamp: datetime = Field(default_factory=lambda: datetime.now(UTC))
    event_type: Literal[
        "observation",
        "model_call",
        "model_response",
        "browser_action",
        "tool_call",
        "tool_result",
        "interruption",
        "interruption.fired",
        "interruption.visible_in_app",
        "interruption.observed_by_agent",
        "interruption.handled",
        "state_change",
        "verifier_result",
        "error",
    ]
    payload: dict[str, Any]
