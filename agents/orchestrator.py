import argparse
import asyncio
import json
import os
import sys
from pathlib import Path

from agents.api_execution_agent import ApiExecutionAgent
from agents.base_agent import BaseAgent
from agents.logging_agent import LoggingAgent
from agents.reporting_agent import ReportingAgent
from agents.ui_automation_agent import UIAutomationAgent
from agents.validation_agent import ValidationAgent
from framework.config.base_config import get_base_url
from products.parabank.api.endpoints.parabank_api import ParaBankApi
from skills.report_skills import AGENT_REPORT_PATH

ROLES = {"ui_automation", "api_execution", "validation", "reporting", "logging"}


def build_agent(role: str) -> BaseAgent:
    if role == "ui_automation":
        return UIAutomationAgent()
    if role == "api_execution":
        base_url = get_base_url("PARABANK_BASE_URL", "https://parabank.parasoft.com/parabank")
        return ApiExecutionAgent(api=ParaBankApi(base_url))
    if role == "validation":
        return ValidationAgent()
    if role == "reporting":
        return ReportingAgent()
    if role == "logging":
        return LoggingAgent()
    raise ValueError(f"Unknown role: {role}")


async def run_role(role: str, task: str, *, report_path: Path = AGENT_REPORT_PATH, **kwargs) -> int:
    agent = build_agent(role)
    logging_agent = LoggingAgent()
    reporting_agent = ReportingAgent()

    # Deterministic agents (e.g. ApiExecutionAgent on an unknown operation)
    # let real errors propagate rather than swallowing them — this is the
    # top-level catch the constitution assigns to the orchestrator.
    try:
        result = await agent.run(task, **kwargs)
    except Exception as exc:
        await logging_agent.run(f"[{role}] task={task!r} raised {type(exc).__name__}: {exc}", level="error")
        await reporting_agent.run(
            task,
            source_role=role,
            success=False,
            steps_taken=0,
            metadata={"error": type(exc).__name__},
            report_path=report_path,
        )
        print(f"{role} raised {type(exc).__name__}: {exc}")
        return 1

    await logging_agent.run(f"[{role}] task={task!r} success={result.success}")
    await reporting_agent.run(
        task,
        source_role=role,
        success=result.success,
        steps_taken=result.steps_taken,
        metadata=result.metadata,
        report_path=report_path,
    )

    print(result)
    return 0 if result.success else 1


def _parse_kwargs(pairs: list[str]) -> dict:
    parsed = {}
    for pair in pairs:
        key, _, raw_value = pair.partition("=")
        try:
            parsed[key] = json.loads(raw_value)
        except json.JSONDecodeError:
            parsed[key] = raw_value
    return parsed


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="agents.orchestrator")
    subparsers = parser.add_subparsers(dest="command", required=True)

    run_parser = subparsers.add_parser("run")
    run_parser.add_argument("role", choices=sorted(ROLES))
    run_parser.add_argument("--task", required=True)
    run_parser.add_argument("--param", action="append", default=[], help="key=value, repeatable")
    run_parser.add_argument("--report-path", default=None)

    args = parser.parse_args(argv)

    kwargs = _parse_kwargs(args.param)
    report_path = Path(args.report_path) if args.report_path else AGENT_REPORT_PATH

    return asyncio.run(run_role(args.role, args.task, report_path=report_path, **kwargs))


if __name__ == "__main__":
    sys.exit(main())
