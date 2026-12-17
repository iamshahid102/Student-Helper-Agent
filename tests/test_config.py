import pytest
from backend.config import check_api_key, required_key_name


def test_required_key_name():
    assert required_key_name("openai:gpt-5.5") == "OPENAI_API_KEY"
    assert required_key_name("anthropic:claude-sonnet-4-6") == "ANTHROPIC_API_KEY"


def test_missing_key_raises(monkeypatch):
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(RuntimeError):
        check_api_key("openai:gpt-5.5")


def test_key_present_ok(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    check_api_key("openai:gpt-5.5")
