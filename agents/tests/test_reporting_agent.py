import json

from agents.reporting_agent import ReportingAgent
from skills.report_skills import append_run_record


def test_append_run_record_writes_one_json_line(tmp_path):
    report_path = tmp_path / "agent_runs.jsonl"

    append_run_record(
        role="api_execution",
        task="get_accounts",
        success=True,
        steps_taken=1,
        metadata={"status_code": 200},
        report_path=report_path,
    )

    lines = report_path.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 1
    record = json.loads(lines[0])
    assert record["role"] == "api_execution"
    assert record["task"] == "get_accounts"
    assert record["success"] is True
    assert record["steps_taken"] == 1
    assert record["metadata"] == {"status_code": 200}
    assert "timestamp" in record


def test_append_run_record_appends_without_truncating(tmp_path):
    report_path = tmp_path / "agent_runs.jsonl"
    append_run_record(role="a", task="first", success=True, steps_taken=1, metadata={}, report_path=report_path)
    append_run_record(role="b", task="second", success=False, steps_taken=2, metadata={}, report_path=report_path)

    lines = report_path.read_text(encoding="utf-8").strip().splitlines()
    assert len(lines) == 2


async def test_reporting_agent_records_and_reports_success(tmp_path):
    report_path = tmp_path / "agent_runs.jsonl"
    agent = ReportingAgent()

    result = await agent.run(
        "get_accounts",
        source_role="api_execution",
        success=True,
        steps_taken=1,
        metadata={"status_code": 200},
        report_path=report_path,
    )

    assert result.success is True
    assert result.metadata["recorded_role"] == "api_execution"
    record = json.loads(report_path.read_text(encoding="utf-8").strip())
    assert record["role"] == "api_execution"
