import pytest
from fastapi.testclient import TestClient

import server
from ui_helpers import (
    classify_error,
    format_hours,
    tool_label,
)


class FakeHTTPError(Exception):
    def __init__(self, message, status_code=None):
        super().__init__(message)
        self.status_code = status_code


def test_tool_label_map():
    assert tool_label("course_schedule") == "Checked class schedule"
    assert tool_label("define_term") == "Looked up a term"
    assert tool_label("study_hours") == "Calculated study hours"
    assert tool_label("something_else") == "Used a helper tool"
    assert tool_label(None) == "Used a helper tool"


def test_classify_error_invalid_key():
    assert classify_error(FakeHTTPError("bad request", 401)) == "invalid_key"
    assert classify_error(FakeHTTPError("forbidden", 403)) == "invalid_key"
    for message in (
        "Invalid API key provided",
        "API key not valid. Please pass a valid API key.",
        "API_KEY_INVALID",
        "Incorrect API key given",
        "Authentication failed",
    ):
        assert classify_error(Exception(message)) == "invalid_key"


def test_classify_error_model_not_found():
    assert classify_error(FakeHTTPError("missing", 404)) == "model_not_found"
    assert (
        classify_error(Exception("The model gemini-x was not found"))
        == "model_not_found"
    )
    assert (
        classify_error(Exception("Model foo does not exist"))
        == "model_not_found"
    )


def test_classify_error_rate_limit():
    assert classify_error(FakeHTTPError("slow down", 429)) == "rate_limit"
    for message in (
        "Quota exceeded for this project",
        "Resource exhausted",
        "Too Many Requests",
    ):
        assert classify_error(Exception(message)) == "rate_limit"


def test_classify_error_network():
    assert classify_error(ConnectionError("refused")) == "network"
    assert classify_error(TimeoutError("slow")) == "network"

    class ConnectError(Exception):
        pass

    assert classify_error(ConnectError("boom")) == "network"
    for message in (
        "Connection reset by peer",
        "Request timed out",
        "getaddrinfo failed",
        "DNS lookup failed",
        "Network is unreachable",
        "Failed to establish a new connection",
    ):
        assert classify_error(Exception(message)) == "network"


def test_classify_error_generic_and_order():
    assert classify_error(Exception("something odd happened")) == "generic"
    assert (
        classify_error(
            FakeHTTPError("invalid api key while quota exceeded", 401)
        )
        == "invalid_key"
    )
    assert (
        classify_error(FakeHTTPError("model not found: quota", 404))
        == "model_not_found"
    )
    assert (
        classify_error(Exception("model not found: rate limit"))
        == "model_not_found"
    )
    assert (
        classify_error(FakeHTTPError("connection timeout", 429)) == "rate_limit"
    )


def test_format_hours():
    assert format_hours(3.0) == "3"
    assert format_hours(1.5) == "1.5"
    assert format_hours(7.50) == "7.5"
    assert format_hours(0) == "0"
    assert format_hours(2.005) == "2"


@pytest.fixture
def fake_client(monkeypatch):
    monkeypatch.setenv("UI_FAKE", "1")
    app = server.create_app()
    with TestClient(app) as client:
        yield client, app


def test_health_fake_mode(monkeypatch):
    monkeypatch.setenv("UI_FAKE", "1")
    with TestClient(server.create_app()) as client:
        response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "fake_mode": True}

    monkeypatch.delenv("UI_FAKE", raising=False)
    with TestClient(server.create_app()) as client:
        response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "fake_mode": False}


def test_chat_flow_and_tool_chips(fake_client):
    client, _ = fake_client
    response = client.post(
        "/api/chat",
        json={
            "thread_id": "web-11111111-1111-1111-1111-111111111111",
            "message": "When is the Python class?",
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert "Mon & Wed, 7-9 PM" in data["reply"]
    assert data["tools"] == ["Checked class schedule"]
    assert "course_schedule" not in response.text


def test_chat_memory_and_new_thread(fake_client):
    client, app = fake_client
    thread_a = "web-aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa"
    thread_b = "web-bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb"

    first = client.post(
        "/api/chat",
        json={
            "thread_id": thread_a,
            "message": "Hi, I'm Ali. When is the LangChain class?",
        },
    )
    assert first.status_code == 200
    assert "Sat, 3-6 PM" in first.json()["reply"]

    second = client.post(
        "/api/chat",
        json={"thread_id": thread_a, "message": "What's my name?"},
    )
    assert second.status_code == 200
    assert "Ali" in second.json()["reply"]

    other = client.post(
        "/api/chat",
        json={"thread_id": thread_b, "message": "What's my name?"},
    )
    assert other.status_code == 200
    assert "Ali" not in other.json()["reply"]

    calls = app.state.fake_agent.calls
    assert calls[0]["config"]["configurable"]["thread_id"] == thread_a
    assert calls[1]["config"]["configurable"]["thread_id"] == thread_a
    assert calls[2]["config"]["configurable"]["thread_id"] == thread_b


def test_chat_whitespace_rejected(fake_client):
    client, _ = fake_client
    response = client.post(
        "/api/chat",
        json={
            "thread_id": "web-11111111-1111-1111-1111-111111111111",
            "message": "   ",
        },
    )
    assert response.status_code == 422
