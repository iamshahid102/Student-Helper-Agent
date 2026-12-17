"""Live tests: call the real model. Skipped automatically without an API key."""
import os
import pytest
from backend.config import required_key_name

pytestmark = pytest.mark.skipif(
    not os.getenv(required_key_name() or "OPENAI_API_KEY"),
    reason="API key not set",
)


def ask(agent, text, config):
    r = agent.invoke({"messages": [{"role": "user", "content": text}]}, config)
    return r["messages"][-1].content


def test_agent_tools_and_memory():
    from backend.agent import build_agent
    agent = build_agent()
    cfg = {"configurable": {"thread_id": "pytest-1"}}
    assert "3" in ask(agent, "Hi, I'm Ali. When is the LangChain class?", cfg)
    assert "7.5" in ask(agent, "I have 5 topics, 1.5 hours each. Total time?", cfg)
    assert "ali" in ask(agent, "What's my name?", cfg).lower()


def test_planner_structured_output():
    from backend.planner import build_planner, StudyPlan
    r = build_planner().invoke(
        {"messages": [{"role": "user", "content": "Plan 3 topics, 1 hour per topic"}]}
    )
    assert isinstance(r["structured_response"], StudyPlan)
