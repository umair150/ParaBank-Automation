from pathlib import Path

from agents.base_agent import AgentResult, BaseAgent
from skills.report_skills import AGENT_REPORT_PATH, append_run_record


class ReportingAgent(BaseAgent):
    role = "reporting"

    async def run(
        self,
        task: str,
        *,
        source_role: str,
        success: bool,
        steps_taken: int,
        metadata: dict,
        report_path: Path = AGENT_REPORT_PATH,
        **kwargs,
    ) -> AgentResult:
        append_run_record(
            role=source_role,
            task=task,
            success=success,
            steps_taken=steps_taken,
            metadata=metadata,
            report_path=report_path,
        )
        return AgentResult(success=True, output=task, steps_taken=1, metadata={"recorded_role": source_role})
