from agents.base_agent import AgentResult, BaseAgent
from framework.reporting.logger import logger


class LoggingAgent(BaseAgent):
    role = "logging"

    async def run(self, task: str, *, level: str = "info", **kwargs) -> AgentResult:
        log_fn = getattr(logger, level, logger.info)
        log_fn(task)
        return AgentResult(success=True, output=task, steps_taken=1, metadata={"level": level})
