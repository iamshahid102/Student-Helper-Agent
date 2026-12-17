import pytest
from fastapi.testclient import TestClient

from backend import server
from backend.ui_helpers import (
    ERROR_MESSAGES,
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
    assert response.json() == {
        "status": "ok",
        "fake_mode": True,
        "setup_error": None,
    }

    monkeypatch.delenv("UI_FAKE", raising=False)
    with TestClient(server.create_app()) as client:
        response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "ok"
    assert data["fake_mode"] is False
    assert "setup_error" in data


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


def test_missing_key_panel(monkeypatch):
    monkeypatch.delenv("UI_FAKE", raising=False)
    from backend.config import required_key_name

    key_name = required_key_name()
    assert key_name is not None
    monkeypatch.delenv(key_name, raising=False)
    with TestClient(server.create_app()) as client:
        response = client.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["fake_mode"] is False
    assert data["setup_error"] == (
        f"{key_name} is not set. Copy .env.example to .env and add your key."
    )


@pytest.mark.parametrize(
    "exc, expected_class, retryable",
    [
        (FakeHTTPError("bad key", 401), "invalid_key", False),
        (FakeHTTPError("missing model", 404), "model_not_found", False),
        (FakeHTTPError("slow down", 429), "rate_limit", True),
        (ConnectionError("refused"), "network", True),
        (Exception("something odd"), "generic", True),
    ],
)
def test_chat_error_classes(
    monkeypatch, exc, expected_class, retryable
):
    monkeypatch.setenv("UI_FAKE", "1")
    app = server.create_app()
    app.state.fake_agent = server.FakeAgent()
    app.state.fake_agent.fail_next = exc
    with TestClient(app) as client:
        response = client.post(
            "/api/chat",
            json={
                "thread_id": "web-11111111-1111-1111-1111-111111111111",
                "message": "Hello",
            },
        )
    assert response.status_code == 200
    data = response.json()
    assert data["error"] == expected_class
    assert data["message"] == ERROR_MESSAGES[expected_class]
    assert data["retryable"] is retryable
    assert data["count_before"] == 0
    assert str(exc) not in response.text


def test_retry_when_state_saved(fake_client):
    client, app = fake_client
    thread_id = "web-11111111-1111-1111-1111-111111111111"
    app.state.fake_agent = server.FakeAgent()
    app.state.fake_agent.fail_next = ConnectionError("network down")
    app.state.fake_agent.save_before_fail = True

    first = client.post(
        "/api/chat",
        json={"thread_id": thread_id, "message": "What is a tool?"},
    )
    assert first.status_code == 200
    first_data = first.json()
    assert first_data["error"] == "network"
    assert first_data["count_before"] == 0
    assert len(app.state.fake_agent.threads[thread_id]) == 1

    second = client.post(
        "/api/chat",
        json={
            "thread_id": thread_id,
            "message": "What is a tool?",
            "retry": True,
            "count_before": first_data["count_before"],
        },
    )
    assert second.status_code == 200
    second_data = second.json()
    assert second_data["error"] is None
    assert "function the model can call" in second_data["reply"]
    assert second_data["tools"] == ["Looked up a term"]

    calls = app.state.fake_agent.calls
    assert calls[0]["payload"] is not None
    assert calls[1]["payload"] is None
    assert calls[1]["config"]["configurable"]["thread_id"] == thread_id
    user_messages = [
        message
        for message in app.state.fake_agent.threads[thread_id]
        if getattr(message, "content", "") == "What is a tool?"
    ]
    assert len(user_messages) == 1


def test_retry_when_state_not_saved(fake_client):
    client, app = fake_client
    thread_id = "web-22222222-2222-2222-2222-222222222222"
    app.state.fake_agent = server.FakeAgent()
    app.state.fake_agent.fail_next = ConnectionError("network down")
    app.state.fake_agent.save_before_fail = False

    first = client.post(
        "/api/chat",
        json={"thread_id": thread_id, "message": "What is a tool?"},
    )
    assert first.status_code == 200
    first_data = first.json()
    assert first_data["error"] == "network"
    assert first_data["count_before"] == 0
    assert app.state.fake_agent.threads.get(thread_id, []) == []

    second = client.post(
        "/api/chat",
        json={
            "thread_id": thread_id,
            "message": "What is a tool?",
            "retry": True,
            "count_before": first_data["count_before"],
        },
    )
    assert second.status_code == 200
    second_data = second.json()
    assert second_data["error"] is None
    assert "function the model can call" in second_data["reply"]

    calls = app.state.fake_agent.calls
    assert calls[0]["payload"] is not None
    assert calls[1]["payload"] is not None
    assert calls[1]["config"]["configurable"]["thread_id"] == thread_id
    user_messages = [
        message
        for message in app.state.fake_agent.threads[thread_id]
        if getattr(message, "content", "") == "What is a tool?"
    ]
    assert len(user_messages) == 1


def test_no_key_in_logs(monkeypatch, caplog):
    monkeypatch.setenv("GOOGLE_API_KEY", "secret-key-123")
    assert server.scrub_secrets("bad secret-key-123") == "bad ***"
    with caplog.at_level("WARNING"):
        server._log_error("network", Exception("failed with secret-key-123"))
    assert "secret-key-123" not in caplog.text
    assert "network" in caplog.text
    assert "***" in caplog.text


def test_plan_success_and_fields(fake_client):
    client, app = fake_client
    response = client.post(
        "/api/plan",
        json={"message": "Plan LangChain basics, 1 hour per topic"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["error"] is None
    assert data["plan"] == {
        "topics": ["What is an agent?", "Tools in LangChain"],
        "hours_per_topic": 1.0,
        "total_hours": 2.0,
        "tip": "Start with one small tool, then add more.",
    }
    assert app.state.fake_planner.calls == [
        {
            "messages": [
                {
                    "role": "user",
                    "content": "Plan LangChain basics, 1 hour per topic",
                }
            ]
        }
    ]


def test_plan_failure(fake_client):
    client, app = fake_client
    app.state.fake_planner = server.FakePlanner()
    app.state.fake_planner.invalid_next = True
    response = client.post(
        "/api/plan", json={"message": "Make a plan for my exam"}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["plan"] is None
    assert data["error"] == "plan_failure"
    assert data["message"] == ERROR_MESSAGES["plan_failure"]
    assert data["retryable"] is False


def test_plan_model_error_and_retry(fake_client):
    client, app = fake_client
    app.state.fake_planner = server.FakePlanner()
    app.state.fake_planner.fail_next = FakeHTTPError("slow down", 429)
    first = client.post(
        "/api/plan", json={"message": "Plan LangChain basics"}
    )
    assert first.status_code == 200
    first_data = first.json()
    assert first_data["error"] == "rate_limit"
    assert first_data["message"] == ERROR_MESSAGES["rate_limit"]
    assert first_data["retryable"] is True

    second = client.post(
        "/api/plan", json={"message": "Plan LangChain basics"}
    )
    assert second.status_code == 200
    second_data = second.json()
    assert second_data["error"] is None
    assert second_data["plan"]["topics"] == [
        "What is an agent?",
        "Tools in LangChain",
    ]
    assert len(app.state.fake_planner.calls) == 2
    assert app.state.fake_planner.calls[0]["messages"][0]["content"] == (
        "Plan LangChain basics"
    )
    assert app.state.fake_planner.calls[1]["messages"][0]["content"] == (
        "Plan LangChain basics"
    )


def test_plan_does_not_touch_chat_memory(fake_client):
    client, app = fake_client
    thread_id = "web-33333333-3333-3333-3333-333333333333"
    first = client.post(
        "/api/chat",
        json={
            "thread_id": thread_id,
            "message": "Hi, I'm Ali. When is the LangChain class?",
        },
    )
    assert first.status_code == 200
    assert "Ali" in client.post(
        "/api/chat",
        json={"thread_id": thread_id, "message": "What's my name?"},
    ).json()["reply"]

    plan = client.post(
        "/api/plan", json={"message": "Plan LangChain basics"}
    )
    assert plan.status_code == 200
    assert plan.json()["plan"] is not None

    after = client.post(
        "/api/chat",
        json={"thread_id": thread_id, "message": "What's my name?"},
    )
    assert after.status_code == 200
    assert "Ali" in after.json()["reply"]
    assert len(app.state.fake_agent.calls) == 3
    assert len(app.state.fake_planner.calls) == 1
    assert app.state.fake_planner.calls[0]["messages"][0]["content"] == (
        "Plan LangChain basics"
    )


def test_plan_whitespace_rejected(fake_client):
    client, _ = fake_client
    response = client.post("/api/plan", json={"message": "   "})
    assert response.status_code == 422
