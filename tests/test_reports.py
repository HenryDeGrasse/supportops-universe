import json
import csv

import pytest

from supportops.reports.generate import generate_report
from supportops.runner.eval import run_suite


def test_report_writes_csv_and_summary_json(tmp_path) -> None:
    run_dir = run_suite("pilot_15", "null")
    assert (run_dir / "report.md").exists()
    assert (run_dir / "metrics.csv").exists()
    assert (run_dir / "summary.json").exists()

    # Explicit report command path remains idempotent against an existing run.
    report = generate_report(run_dir)
    assert "Failure Examples" in report
    assert "Failure Tag Frequency" in report
    assert "Difficulty/category" in report
    assert "Instruction:" in report
    assert "Replay: `uv run supportops replay" in report
    assert "| Failure tag | Count | Frequency |" in report
    assert "Average errors" in report
    assert "Average app surfaces visited" in report
    assert "Interruption fire rate" in report
    assert "Interruption visibility rate" in report
    assert "Interruption observation rate" in report
    assert "Interruption handled rate" in report
    assert "Required-app coverage" in report
    assert "Browser-depth coverage" in report
    assert "Terminal Reasons" in report
    assert (run_dir / "metrics.csv").exists()
    assert (run_dir / "failure_taxonomy.json").exists()
    assert (run_dir / "failure_chart.md").exists()
    assert "failed_to_update_ticket" in (run_dir / "failure_chart.md").read_text()
    failure_examples = (run_dir / "failure_examples.md").read_text()
    assert "Difficulty/category:" in failure_examples
    assert "Instruction:" in failure_examples
    assert "Replay: `uv run supportops replay" in failure_examples
    with (run_dir / "metrics.csv").open() as handle:
        row = next(csv.DictReader(handle))
    assert "error_count" in row
    assert "terminal_reason" in row
    assert "app_surfaces_visited" in row
    assert "required_apps_visited" in row
    assert "minimum_browser_actions_met" in row
    assert "interruption_expected" in row
    assert "interruption_fired" in row
    assert "interruption_visible" in row
    assert "interruption_observed" in row
    assert "interruption_handled" in row
    summary = json.loads((run_dir / "summary.json").read_text())
    config = json.loads((run_dir / "config.json").read_text())
    assert summary["episodes"] == 15
    assert summary["pass_rate"] == 0
    assert summary["pass_at_1"] == 0
    assert summary["average_errors"] == 0
    assert "average_app_surfaces_visited" in summary
    assert "required_app_coverage" in summary
    assert "browser_depth_coverage" in summary
    assert "interruption_fire_rate" in summary
    assert "interruption_visibility_rate" in summary
    assert "interruption_observation_rate" in summary
    assert "interruption_handled_rate" in summary
    assert summary["terminal_reasons"] == {"null agent": 15}
    assert config["mode"] == "suite"
    assert config["suite"] == "pilot_15"
    assert config["agent_name"] == "null"
    assert len(config["task_ids"]) == 15


def test_report_rejects_missing_results_json(tmp_path) -> None:
    with pytest.raises(FileNotFoundError, match="Missing results.json"):
        generate_report(tmp_path / "run")


def test_report_rejects_malformed_results_schema(tmp_path) -> None:
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    (run_dir / "results.json").write_text(json.dumps({"episodes": [{"task_id": "refund_easy_001"}], "pass_rate": 0}))

    with pytest.raises(ValueError, match="missing required field"):
        generate_report(run_dir)
