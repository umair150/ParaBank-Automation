import pytest

from agents.api_execution_agent import ApiExecutionAgent
from skills.api_skills import call_operation


class _FakeResponse:
    def __init__(self, status_code):
        self.status_code = status_code


class _FakeApi:
    async def get_accounts(self, customer_id):
        return _FakeResponse(200)


async def test_call_operation_dispatches_to_named_method():
    response = await call_operation(_FakeApi(), "get_accounts", customer_id=12345)
    assert response.status_code == 200


async def test_call_operation_raises_key_error_for_unknown_operation():
    with pytest.raises(KeyError):
        await call_operation(_FakeApi(), "not_a_real_operation")


async def test_api_execution_agent_succeeds_on_2xx_response():
    agent = ApiExecutionAgent(api=_FakeApi())
    result = await agent.run("get_accounts", customer_id=12345)
    assert result.success is True
    assert result.metadata["status_code"] == 200


async def test_api_execution_agent_raises_for_unknown_operation():
    # Deterministic agents let exceptions propagate (matches today's
    # pytest style) — the orchestrator (Task 7) is what catches these.
    agent = ApiExecutionAgent(api=_FakeApi())
    with pytest.raises(KeyError):
        await agent.run("not_a_real_operation")
