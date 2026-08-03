from agents.logging_agent import LoggingAgent


async def test_logging_agent_logs_the_task_message_at_info_by_default(caplog):
    agent = LoggingAgent()
    with caplog.at_level("INFO"):
        result = await agent.run("[ui_automation] task='login' success=True")

    assert result.success is True
    assert result.metadata["level"] == "info"
    assert "task='login' success=True" in caplog.text


async def test_logging_agent_logs_at_the_requested_level(caplog):
    agent = LoggingAgent()
    with caplog.at_level("ERROR"):
        result = await agent.run("something went wrong", level="error")

    assert result.metadata["level"] == "error"
    assert "something went wrong" in caplog.text
