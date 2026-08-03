import time
from dataclasses import dataclass
from typing import Any, Awaitable, Callable, Optional

from browser_use import Agent, BrowserProfile, ChatAnthropic


@dataclass
class BrowserRunResult:
    final_url: str
    steps_taken: int
    hit_max_steps: bool
    duration_seconds: float
    total_tokens: int
    cost_usd: float
    agent_self_reported_success: bool
    verified: Optional[bool] = None


async def run_browser_goal(
    goal: str,
    model_id: str,
    api_key: str,
    max_steps: int,
    verify: Optional[Callable[[Any], Awaitable[bool]]] = None,
    extend_system_message: Optional[str] = None,
) -> BrowserRunResult:
    """Drives a browser toward `goal` via an LLM (browser-use + Claude).
    Returns the observed outcome — steps taken, final URL, cost — but
    NEVER a pass/fail verdict. If `verify` is given, it is awaited with
    the final page (before the browser session is closed) and its result
    is stored as `verified`; the caller decides what that means."""
    llm = ChatAnthropic(model=model_id, api_key=api_key)
    agent = Agent(
        task=goal,
        llm=llm,
        browser_profile=BrowserProfile(keep_alive=True),
        extend_system_message=extend_system_message,
    )

    start = time.monotonic()
    history = await agent.run(max_steps=max_steps)
    duration = time.monotonic() - start

    current_page = await agent.browser_session.get_current_page()
    final_url = await current_page.get_url()

    verified = await verify(current_page) if verify is not None else None

    await agent.browser_session.kill()

    usage = history.usage
    total_tokens = usage.total_tokens if usage else 0
    cost_usd = usage.total_cost if usage else 0.0

    return BrowserRunResult(
        final_url=final_url,
        steps_taken=history.number_of_steps(),
        hit_max_steps=history.number_of_steps() >= max_steps,
        duration_seconds=round(duration, 2),
        total_tokens=total_tokens,
        cost_usd=round(cost_usd, 5),
        agent_self_reported_success=history.is_successful(),
        verified=verified,
    )
