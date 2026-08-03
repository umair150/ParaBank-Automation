from dataclasses import replace

import pytest

import agents.ui_automation_agent as ui_module
from agents.ui_automation_agent import UIAutomationAgent
from skills.browser_skills import BrowserRunResult


def _fake_result(**overrides) -> BrowserRunResult:
    base = BrowserRunResult(
        final_url="https://parabank.parasoft.com/parabank/overview.htm",
        steps_taken=4,
        hit_max_steps=False,
        duration_seconds=1.23,
        total_tokens=500,
        cost_usd=0.001,
        agent_self_reported_success=True,
        verified=True,
    )
    return replace(base, **overrides)


def test_browser_run_result_defaults_verified_to_none():
    result = BrowserRunResult(
        final_url="https://example.com",
        steps_taken=1,
        hit_max_steps=False,
        duration_seconds=0.1,
        total_tokens=10,
        cost_usd=0.0,
        agent_self_reported_success=True,
    )
    assert result.verified is None


def test_ui_agent_requires_an_api_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    with pytest.raises(RuntimeError):
        UIAutomationAgent(api_key=None)


async def test_ui_agent_succeeds_when_verify_passes(monkeypatch):
    async def fake_run_browser_goal(**kwargs):
        return _fake_result(verified=True)

    monkeypatch.setattr(ui_module, "run_browser_goal", fake_run_browser_goal)

    agent = UIAutomationAgent(api_key="test-key")
    result = await agent.run("log in and reach the accounts overview page")

    assert result.success is True
    assert result.steps_taken == 4
    assert result.output == "https://parabank.parasoft.com/parabank/overview.htm"


async def test_ui_agent_fails_when_verify_fails(monkeypatch):
    async def fake_run_browser_goal(**kwargs):
        return _fake_result(verified=False)

    monkeypatch.setattr(ui_module, "run_browser_goal", fake_run_browser_goal)

    agent = UIAutomationAgent(api_key="test-key")
    result = await agent.run("log in and reach the accounts overview page")

    assert result.success is False


async def test_ui_agent_fails_when_no_verify_was_supplied(monkeypatch):
    async def fake_run_browser_goal(**kwargs):
        return _fake_result(verified=None)

    monkeypatch.setattr(ui_module, "run_browser_goal", fake_run_browser_goal)

    agent = UIAutomationAgent(api_key="test-key")
    result = await agent.run("log in and reach the accounts overview page")

    assert result.success is False


async def test_ui_agent_catches_errors_from_the_browser_run(monkeypatch):
    async def fake_run_browser_goal(**kwargs):
        raise RuntimeError("browser crashed")

    monkeypatch.setattr(ui_module, "run_browser_goal", fake_run_browser_goal)

    agent = UIAutomationAgent(api_key="test-key")
    result = await agent.run("log in")

    assert result.success is False
    assert result.metadata["error"] == "RuntimeError"


class _FakePage:
    def __init__(self, url: str, has_logout_link: bool):
        self._url = url
        self._has_logout_link = has_logout_link

    async def get_url(self):
        return self._url

    async def evaluate(self, script):
        return self._has_logout_link


async def test_verify_reached_accounts_overview_true_when_logged_in():
    page = _FakePage("https://parabank.parasoft.com/parabank/overview.htm", has_logout_link=True)
    assert await ui_module._verify_reached_accounts_overview(page) is True


async def test_verify_reached_accounts_overview_false_without_logout_link():
    page = _FakePage("https://parabank.parasoft.com/parabank/overview.htm", has_logout_link=False)
    assert await ui_module._verify_reached_accounts_overview(page) is False


async def test_verify_reached_accounts_overview_false_on_wrong_page():
    page = _FakePage("https://parabank.parasoft.com/parabank/index.htm", has_logout_link=True)
    assert await ui_module._verify_reached_accounts_overview(page) is False


async def test_run_login_scenario_registers_a_user_then_runs_the_agent(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")

    async def fake_register_login_test_user():
        return {"username": "ui_agent_123456789", "password": "Test@1234"}

    async def fake_run_browser_goal(**kwargs):
        assert "ui_agent_123456789" in kwargs["goal"]
        assert "Test@1234" in kwargs["goal"]
        return _fake_result(verified=True)

    monkeypatch.setattr(ui_module, "_register_login_test_user", fake_register_login_test_user)
    monkeypatch.setattr(ui_module, "run_browser_goal", fake_run_browser_goal)

    result = await ui_module.run_login_scenario()

    assert result.success is True
