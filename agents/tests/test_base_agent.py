from agents.base_agent import AgentResult, load_constitution


def test_agent_result_defaults_metadata_to_empty_dict():
    result = AgentResult(success=True, output="ok", steps_taken=1)
    assert result.metadata == {}


def test_load_constitution_reads_a_single_file():
    text = load_constitution("core_principles.md")
    assert "never decide pass/fail" in text


def test_load_constitution_joins_multiple_files_in_order():
    text = load_constitution("core_principles.md", "safety_limits.md")
    assert text.index("never decide pass/fail") < text.index("MAX_STEPS")
