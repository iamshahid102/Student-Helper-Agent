import inspect

from backend.utils import extract_text


def test_extract_text_string():
    assert extract_text("Hello there") == "Hello there"
    assert extract_text("") == ""


def test_extract_text_blocks():
    content = [
        {"type": "text", "text": "Hello"},
        {"type": "text", "text": " world"},
    ]
    assert extract_text(content) == "Hello world"


def test_extract_text_mixed_and_empty():
    content = [
        {"type": "tool_use", "name": "study_hours", "input": {}},
        {"type": "text", "text": "First. "},
        {"type": "image", "url": "x"},
        {"type": "text", "text": "Second."},
    ]
    assert extract_text(content) == "First. Second."
    assert extract_text([]) == ""
    assert extract_text(None) == ""


def test_main_uses_shared_extract_text(monkeypatch, capsys):
    from backend import main

    assert "from .utils import extract_text" in inspect.getsource(main)

    class FakeAgent:
        def invoke(self, payload, config):
            return {
                "messages": [
                    type(
                        "Msg",
                        (),
                        {"content": [{"type": "text", "text": "Plain reply"}]},
                    )()
                ]
            }

    monkeypatch.setattr(main, "build_agent", lambda: FakeAgent())
    answers = iter(["hello", "exit"])
    monkeypatch.setattr("builtins.input", lambda prompt="": next(answers))

    main.main()

    out = capsys.readouterr().out
    assert "Agent: Plain reply" in out
    assert "type" not in out
