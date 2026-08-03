import asyncio
import os
import time

from dotenv import load_dotenv

from agents.base_agent import AgentResult, BaseAgent, load_constitution
from products.parabank.api.config import BASE_URL as PARABANK_BASE_URL
from products.parabank.api.endpoints.parabank_api import ParaBankApi
from skills.browser_skills import run_browser_goal

load_dotenv()

MODEL_ID = os.getenv("AGENT_MODEL_ID", "claude-haiku-4-5")
MAX_STEPS = int(os.getenv("AGENT_MAX_STEPS", "15"))


class UIAutomationAgent(BaseAgent):
    role = "ui_automation"

    def __init__(self, model_id: str = MODEL_ID, max_steps: int = MAX_STEPS, api_key: str | None = None):
        self.model_id = model_id
        self.max_steps = max_steps
        self.api_key = api_key or os.environ.get("ANTHROPIC_API_KEY")
        if not self.api_key:
            raise RuntimeError(
                "ANTHROPIC_API_KEY is not set. Copy .env.example to .env and add your key."
            )

    async def run(self, task: str, *, verify=None, **kwargs) -> AgentResult:
        constitution_text = load_constitution("core_principles.md", "safety_limits.md")
        try:
            result = await run_browser_goal(
                goal=task,
                model_id=self.model_id,
                api_key=self.api_key,
                max_steps=self.max_steps,
                verify=verify,
                extend_system_message=constitution_text,
            )
        except Exception as exc:
            return AgentResult(success=False, output=str(exc), steps_taken=0, metadata={"error": type(exc).__name__})

        return AgentResult(
            success=bool(result.verified),
            output=result.final_url,
            steps_taken=result.steps_taken,
            metadata={
                "duration_seconds": result.duration_seconds,
                "total_tokens": result.total_tokens,
                "cost_usd": result.cost_usd,
                "hit_max_steps": result.hit_max_steps,
                "agent_self_reported_success": result.agent_self_reported_success,
            },
        )


async def _register_login_test_user() -> dict:
    """Registers a brand-new ParaBank customer via ParaBankApi.register_customer
    — the same REST path products/parabank/api/conftest.py's own
    `registered_customer` fixture uses — so this scenario's setup is
    ordinary, deterministic code, not something the LLM agent does."""
    suffix = str(int(time.time() * 1000))[-9:]
    credentials = {"username": f"ui_agent_{suffix}", "password": "Test@1234"}
    api = ParaBankApi(PARABANK_BASE_URL)
    try:
        await api.register_customer({
            "first_name": "UiAgent",
            "last_name": "Test",
            "address": "123 Test Street",
            "city": "Testville",
            "state": "CA",
            "zip_code": "90210",
            "phone": "5551234567",
            "ssn": suffix,
            **credentials,
        })
    finally:
        await api.client.aclose()
    return credentials


async def _verify_reached_accounts_overview(page) -> bool:
    """The deterministic check this scenario's run always ends with —
    never the LLM's own opinion of success. Mirrors agentic-poc's exact
    check: the final URL contains overview.htm AND the DOM has a
    'Log Out' link."""
    url = await page.get_url()
    has_logout_link = await page.evaluate(
        "() => Array.from(document.querySelectorAll('a'))"
        ".some(a => a.textContent.trim() === 'Log Out')"
    )
    return "overview.htm" in url and bool(has_logout_link)


async def run_login_scenario(base_url: str = PARABANK_BASE_URL) -> AgentResult:
    """The UI automation agent's first concrete scenario, graduating
    agentic-poc's agentic_login_test.py: register a fresh customer, then
    have the agent log in and reach the Accounts Overview page."""
    credentials = await _register_login_test_user()
    goal = (
        f"Go to {base_url}/index.htm and log in to the ParaBank demo "
        f"banking site using username '{credentials['username']}' and "
        f"password '{credentials['password']}'. Confirm you have reached "
        f"the Accounts Overview page after logging in."
    )
    agent = UIAutomationAgent()
    return await agent.run(goal, verify=_verify_reached_accounts_overview)


if __name__ == "__main__":
    result = asyncio.run(run_login_scenario())
    print(result)
