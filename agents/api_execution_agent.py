from agents.base_agent import AgentResult, BaseAgent
from skills.api_skills import call_operation


class ApiExecutionAgent(BaseAgent):
    role = "api_execution"

    def __init__(self, api):
        self.api = api

    async def run(self, task: str, **params) -> AgentResult:
        # No try/except here: an unknown operation is a real caller bug,
        # not an expected outcome — it propagates up to the orchestrator,
        # matching how the rest of this suite treats real errors as visible
        # rather than swallowed (see constitution/core_principles.md).
        response = await call_operation(self.api, task, **params)
        return AgentResult(
            success=response.status_code < 400,
            output=response,
            steps_taken=1,
            metadata={"status_code": response.status_code},
        )
