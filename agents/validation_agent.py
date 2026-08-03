from agents.base_agent import AgentResult, BaseAgent
from skills.validation_skills import compare_expected


class ValidationAgent(BaseAgent):
    role = "validation"

    async def run(self, task: str, *, actual: dict, expected: dict, **kwargs) -> AgentResult:
        matches, mismatches = compare_expected(actual, expected)
        return AgentResult(
            success=matches,
            output=mismatches,
            steps_taken=1,
            metadata={"checked_keys": list(expected.keys())},
        )
