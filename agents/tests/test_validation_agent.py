from agents.validation_agent import ValidationAgent
from skills.validation_skills import compare_expected


def test_compare_expected_reports_no_mismatches_on_match():
    matches, mismatches = compare_expected(actual={"balance": 100}, expected={"balance": 100})
    assert matches is True
    assert mismatches == []


def test_compare_expected_reports_each_mismatch():
    matches, mismatches = compare_expected(
        actual={"balance": 90, "status": "open"},
        expected={"balance": 100, "status": "open"},
    )
    assert matches is False
    assert mismatches == ["balance: expected=100 actual=90"]


def test_compare_expected_treats_missing_key_as_mismatch():
    matches, mismatches = compare_expected(actual={}, expected={"balance": 100})
    assert matches is False
    assert mismatches == ["balance: expected=100 actual='<missing>'"]


async def test_validation_agent_succeeds_on_match():
    agent = ValidationAgent()
    result = await agent.run("check_balance", actual={"balance": 100}, expected={"balance": 100})
    assert result.success is True
    assert result.metadata["checked_keys"] == ["balance"]


async def test_validation_agent_fails_on_mismatch():
    agent = ValidationAgent()
    result = await agent.run("check_balance", actual={"balance": 90}, expected={"balance": 100})
    assert result.success is False
    assert result.output == ["balance: expected=100 actual=90"]
