import json
import re
from pathlib import Path
from typing import Literal, cast

from supportops.traces.schema import TraceEvent

TraceEventType = Literal[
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


class TraceWriter:
    def __init__(self, episode_dir: Path, episode_id: str) -> None:
        self.episode_dir = episode_dir
        self.episode_id = episode_id
        self.episode_dir.mkdir(parents=True, exist_ok=True)
        (self.episode_dir / "screenshots").mkdir(exist_ok=True)
        self.path = self.episode_dir / "trace.jsonl"

    def write(self, step: int, event_type: str, payload: dict) -> None:
        event = TraceEvent(
            episode_id=self.episode_id,
            step=step,
            event_type=cast(TraceEventType, event_type),
            payload=redact(payload),
        )
        with self.path.open("a") as handle:
            handle.write(event.model_dump_json() + "\n")


def redact(payload: dict) -> dict:
    return _redact_value(json.loads(json.dumps(payload, default=str)))


def _redact_value(value):
    if isinstance(value, dict):
        redacted = {}
        for key, child in value.items():
            if should_redact_key(str(key)):
                redacted[key] = "[redacted]"
            else:
                redacted[key] = _redact_value(child)
        return redacted
    if isinstance(value, list):
        return [_redact_value(child) for child in value]
    if isinstance(value, str):
        return redact_string(value)
    return value


def should_redact_key(key: str) -> bool:
    lowered = key.lower()
    if lowered in {"input_tokens", "output_tokens", "prompt_tokens", "completion_tokens", "total_tokens"}:
        return False
    return any(marker in lowered for marker in ("key", "secret", "authorization", "password")) or lowered.endswith("_token")


def redact_string(value: str) -> str:
    value = re.sub(r"sk-[A-Za-z0-9_-]{8,}", "[redacted]", value)
    value = re.sub(r"Bearer\s+[A-Za-z0-9._~+/=-]{8,}", "Bearer [redacted]", value, flags=re.IGNORECASE)
    value = re.sub(r"(OPENAI_API_KEY|SUPPORTOPS_OPENAI_API_KEY|OPENROUTER_API_KEY)=\S+", r"\1=[redacted]", value)
    return value
