from pathlib import Path

import pytest
from typer.testing import CliRunner
from pydantic import ValidationError

from supportops.cli import app
from supportops.traces.schema import TraceEvent
from supportops.traces.writer import redact


def test_trace_event_schema_matches_goal_taxonomy() -> None:
    required_event_types = {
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
    }
    annotation = TraceEvent.model_fields["event_type"].annotation
    allowed_event_types = set(annotation.__args__)
    assert required_event_types == allowed_event_types

    event = TraceEvent(episode_id="episode-1", step=1, event_type="observation", payload={"text": "Inbox"})
    assert event.event_type == "observation"

    with pytest.raises(ValidationError):
        TraceEvent(episode_id="episode-1", step=1, event_type="unknown_event", payload={})


def test_trace_redaction_is_recursive() -> None:
    payload = {
        "OPENAI_API_KEY": "top",
        "nested": {"authorization": "bearer", "safe": "value"},
        "items": [{"access_token": "token", "name": "kept"}],
        "usage": {"input_tokens": 10, "output_tokens": 5, "total_tokens": 15},
        "prompt": "call with OPENAI_API_KEY=sk-proj-secret12345 and Bearer abcdefghijklmnop",
    }
    assert redact(payload) == {
        "OPENAI_API_KEY": "[redacted]",
        "nested": {"authorization": "[redacted]", "safe": "value"},
        "items": [{"access_token": "[redacted]", "name": "kept"}],
        "usage": {"input_tokens": 10, "output_tokens": 5, "total_tokens": 15},
        "prompt": "call with OPENAI_API_KEY=[redacted] and Bearer [redacted]",
    }


def test_replay_accepts_trace_file_path(tmp_path: Path) -> None:
    trace = tmp_path / "trace.jsonl"
    trace.write_text('{"step":1,"event_type":"observation","payload":{"text":"Inbox"}}\n')
    result = CliRunner().invoke(app, ["replay", str(trace)])
    assert result.exit_code == 0
    assert "step 1 | observation | Inbox" in result.stdout


def test_replay_accepts_episode_directory_path(tmp_path: Path) -> None:
    episode_dir = tmp_path / "episodes" / "refund_easy_001"
    episode_dir.mkdir(parents=True)
    (episode_dir / "trace.jsonl").write_text(
        '{"step":2,"event_type":"browser_action","payload":{"action":{"type":"click","target":"refund-order-button"}}}\n'
    )

    result = CliRunner().invoke(app, ["replay", str(episode_dir)])

    assert result.exit_code == 0
    assert "step 2 | browser_action | action=click target=refund-order-button" in result.stdout


def test_replay_raw_outputs_jsonl(tmp_path: Path) -> None:
    trace = tmp_path / "trace.jsonl"
    line = '{"step":2,"event_type":"error","payload":{"failure_tag":"tool_loop"}}'
    trace.write_text(line + "\n")
    result = CliRunner().invoke(app, ["replay", str(trace), "--raw"])
    assert result.exit_code == 0
    assert line in result.stdout


def test_replay_reports_malformed_trace_without_traceback(tmp_path: Path) -> None:
    trace = tmp_path / "trace.jsonl"
    trace.write_text("{not-json}\n")

    result = CliRunner().invoke(app, ["replay", str(trace)])

    assert result.exit_code == 1
    assert "ERROR trace.jsonl contains invalid JSON on line 1" in result.stdout
