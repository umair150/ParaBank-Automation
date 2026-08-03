import json

import agents.orchestrator as orchestrator_module
from agents.base_agent import AgentResult, BaseAgent


class _StubAgent(BaseAgent):
    role = "logging"

    def __init__(self, success: bool):
        self._success = success

    async def run(self, task: str, **kwargs) -> AgentResult:
        return AgentResult(success=self._success, output=task, steps_taken=1, metadata={})


def test_parse_kwargs_parses_json_values():
    parsed = orchestrator_module._parse_kwargs(["amount=100", "note=hello"])
    assert parsed == {"amount": 100, "note": "hello"}


async def test_run_role_returns_zero_and_records_on_success(monkeypatch, tmp_path):
    monkeypatch.setattr(orchestrator_module, "build_agent", lambda role: _StubAgent(success=True))
    report_path = tmp_path / "agent_runs.jsonl"

    exit_code = await orchestrator_module.run_role("logging", "do the thing", report_path=report_path)

    assert exit_code == 0
    record = json.loads(report_path.read_text(encoding="utf-8").strip())
    assert record["role"] == "logging"
    assert record["success"] is True


async def test_run_role_returns_one_on_failure(monkeypatch, tmp_path):
    monkeypatch.setattr(orchestrator_module, "build_agent", lambda role: _StubAgent(success=False))
    report_path = tmp_path / "agent_runs.jsonl"

    exit_code = await orchestrator_module.run_role("logging", "do the thing", report_path=report_path)

    assert exit_code == 1


class _RaisingAgent(BaseAgent):
    role = "api_execution"

    async def run(self, task: str, **kwargs) -> AgentResult:
        raise KeyError("not_a_real_operation")


async def test_run_role_catches_agent_exceptions_and_records_failure(monkeypatch, tmp_path):
    monkeypatch.setattr(orchestrator_module, "build_agent", lambda role: _RaisingAgent())
    report_path = tmp_path / "agent_runs.jsonl"

    exit_code = await orchestrator_module.run_role(
        "api_execution", "not_a_real_operation", report_path=report_path
    )

    assert exit_code == 1
    record = json.loads(report_path.read_text(encoding="utf-8").strip())
    assert record["success"] is False
    assert record["metadata"]["error"] == "KeyError"


def test_main_runs_the_logging_role_end_to_end(tmp_path):
    report_path = tmp_path / "agent_runs.jsonl"

    exit_code = orchestrator_module.main(
        ["run", "logging", "--task", "hello from cli", "--report-path", str(report_path)]
    )

    assert exit_code == 0
    record = json.loads(report_path.read_text(encoding="utf-8").strip())
    assert record["role"] == "logging"
    assert record["task"] == "hello from cli"
