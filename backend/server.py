"""Student Helper Agent - FastAPI backend for the React web UI."""
import logging
import os
import re
from functools import lru_cache
from types import SimpleNamespace

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .ui_helpers import (
    ERROR_MESSAGES,
    RETRYABLE_ERRORS,
    classify_error,
    tool_label,
)
from .utils import extract_text

EMPTY_REPLY_TEXT = "I did not get an answer. Please try again."

logger = logging.getLogger("student_helper.ui")


def is_fake_mode():
    return os.getenv("UI_FAKE") == "1"


def _secret_values():
    values = []
    for name, value in os.environ.items():
        if name.endswith("_API_KEY") and value:
            values.append(value)
    return sorted(set(values), key=len, reverse=True)


def scrub_secrets(text):
    """Replace known API key values in text with ***."""
    if not text:
        return ""
    result = str(text)
    for value in _secret_values():
        result = result.replace(value, "***")
    return result


def _log_error(error_class, exc):
    """Log only the error class and a short scrubbed message."""
    safe = scrub_secrets(str(exc))[:200]
    logger.warning("UI model error [%s]: %s", error_class, safe)


def _setup_error():
    """Return the missing-key message, or None when setup is complete."""
    if is_fake_mode():
        return None
    try:
        from .config import check_api_key

        check_api_key()
    except RuntimeError as exc:
        return str(exc)
    return None


def _config_thread_id(config):
    if isinstance(config, dict):
        return config.get("configurable", {}).get("thread_id")
    return None


class FakeAgent:
    """Stand-in chat agent used when UI_FAKE=1.

    It keeps simple in-memory history per thread_id so memory, tool chips,
    and New chat can be tested without an API key. Tests can set fail_next
    to simulate a model error before or after saving the user message.
    """

    def __init__(self):
        self.threads = {}
        self.names = {}
        self.calls = []
        self.fail_next = None
        self.save_before_fail = True

    def _history(self, config):
        thread_id = _config_thread_id(config)
        return self.threads.setdefault(thread_id, [])

    def get_state(self, config=None):
        return {"values": {"messages": list(self._history(config))}}

    def invoke(self, payload, config=None):
        self.calls.append({"payload": payload, "config": config})
        thread_id = _config_thread_id(config)
        history = self._history(config)

        if payload is None:
            text = (
                extract_text(getattr(history[-1], "content", ""))
                if history
                else ""
            )
        else:
            messages = (
                payload.get("messages") if isinstance(payload, dict) else None
            )
            text = extract_text(messages[-1].get("content")) if messages else ""
            if self.fail_next is not None and not self.save_before_fail:
                exc = self.fail_next
                self.fail_next = None
                raise exc
            history.append(SimpleNamespace(content=text))

        if self.fail_next is not None:
            exc = self.fail_next
            self.fail_next = None
            raise exc

        match = re.search(
            r"(?:i'?m|i am|my name is)\s+([A-Za-z]+)", text, re.IGNORECASE
        )
        if match:
            self.names[thread_id] = match.group(1).rstrip(".,!?")

        lower = text.lower()
        tool_name = None
        if "python class" in lower:
            tool_name = "course_schedule"
            reply = "The Python class is on Mon & Wed, 7-9 PM."
        elif "langchain class" in lower:
            tool_name = "course_schedule"
            reply = "The LangChain class is on Sat, 3-6 PM."
        elif "what is a tool" in lower:
            tool_name = "define_term"
            reply = "A tool is a function the model can call."
        elif "5 topics" in lower and "1.5" in lower:
            tool_name = "study_hours"
            reply = "7.5 hours in total."
        elif "my name" in lower:
            name = self.names.get(thread_id)
            reply = (
                f"Your name is {name}." if name else "I do not know your name yet."
            )
        else:
            reply = f"This is a test reply from the fake agent. You said: {text}"

        if tool_name:
            history.append(
                SimpleNamespace(
                    content="",
                    tool_calls=[
                        {"name": tool_name, "args": {}, "id": "fake-call-1"}
                    ],
                )
            )
        history.append(SimpleNamespace(content=reply))
        return {"messages": list(history)}


class FakePlanner:
    """Stand-in planner used when UI_FAKE=1."""

    def __init__(self):
        self.calls = []
        self.fail_next = None
        self.invalid_next = False

    def invoke(self, payload, config=None):
        self.calls.append(payload)
        if self.fail_next is not None:
            exc = self.fail_next
            self.fail_next = None
            raise exc
        if self.invalid_next:
            self.invalid_next = False
            return {"structured_response": None}
        from .planner import StudyPlan

        plan = StudyPlan(
            topics=["What is an agent?", "Tools in LangChain"],
            hours_per_topic=1,
            total_hours=2,
            tip="Start with one small tool, then add more.",
        )
        return {"structured_response": plan}


@lru_cache(maxsize=1)
def _real_agent():
    """Build one real chat agent per server process (keeps InMemorySaver)."""
    from .agent import build_agent

    return build_agent()


@lru_cache(maxsize=1)
def _real_planner():
    """Build one real planner per server process (stateless)."""
    from .planner import build_planner

    return build_planner()


def get_agent(app):
    """Return the chat agent: a fake in test mode, else the cached real one."""
    if is_fake_mode():
        if app.state.fake_agent is None:
            app.state.fake_agent = FakeAgent()
        return app.state.fake_agent
    return _real_agent()


def get_planner(app):
    """Return the planner: a fake in test mode, else the cached real one."""
    if is_fake_mode():
        if app.state.fake_planner is None:
            app.state.fake_planner = FakePlanner()
        return app.state.fake_planner
    return _real_planner()


def _thread_message_count(agent, config):
    """Read the number of messages saved in the thread before this turn."""
    try:
        state = agent.get_state(config)
    except Exception:
        return 0
    if isinstance(state, dict):
        values = state.get("values", state)
    else:
        values = getattr(state, "values", None)
    messages = values.get("messages", []) if isinstance(values, dict) else []
    return len(messages)


def _collect_tool_labels(messages):
    """Find tool calls in this turn's messages and map them to chip labels."""
    labels = []
    for message in messages:
        calls = getattr(message, "tool_calls", None)
        if calls is None and isinstance(message, dict):
            calls = message.get("tool_calls")
        for call in calls or []:
            if isinstance(call, dict):
                name = call.get("name")
            else:
                name = getattr(call, "name", None)
            if isinstance(name, str) and name:
                labels.append(tool_label(name))
    return list(dict.fromkeys(labels))


def _last_reply_text(result):
    """Extract plain text from an agent result."""
    messages = result.get("messages") if isinstance(result, dict) else None
    if not messages:
        return ""
    last = messages[-1]
    content = getattr(last, "content", last)
    if isinstance(last, dict):
        content = last.get("content", "")
    return extract_text(content)


def _extract_plan(result):
    """Return a validated StudyPlan as a dict, or None when invalid."""
    if not isinstance(result, dict):
        return None
    raw = result.get("structured_response")
    if raw is None:
        return None
    try:
        from .planner import StudyPlan

        if isinstance(raw, StudyPlan):
            plan = raw
        elif isinstance(raw, dict):
            plan = StudyPlan(**raw)
        else:
            return None
    except Exception:
        return None
    return {
        "topics": list(plan.topics),
        "hours_per_topic": plan.hours_per_topic,
        "total_hours": plan.total_hours,
        "tip": plan.tip,
    }


class ChatRequest(BaseModel):
    thread_id: str
    message: str
    retry: bool = False
    count_before: int | None = None


class ChatResponse(BaseModel):
    reply: str | None = None
    tools: list[str] = Field(default_factory=list)
    error: str | None = None
    message: str | None = None
    retryable: bool = False
    count_before: int | None = None


class PlanRequest(BaseModel):
    message: str


class PlanData(BaseModel):
    topics: list[str]
    hours_per_topic: float
    total_hours: float
    tip: str


class PlanResponse(BaseModel):
    plan: PlanData | None = None
    error: str | None = None
    message: str | None = None
    retryable: bool = False


def create_app():
    app = FastAPI(title="Student Helper API")
    app.state.fake_agent = None
    app.state.fake_planner = None
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:5173",
            "http://127.0.0.1:5173",
        ],
        allow_methods=["GET", "POST"],
        allow_headers=["Content-Type"],
    )

    @app.get("/api/health")
    def health():
        return {
            "status": "ok",
            "fake_mode": is_fake_mode(),
            "setup_error": _setup_error(),
        }

    @app.post("/api/chat", response_model=ChatResponse)
    def chat(request: ChatRequest):
        thread_id = request.thread_id.strip()
        text = request.message.strip()
        if not thread_id:
            raise HTTPException(status_code=422, detail="Thread id is empty.")
        if not text:
            raise HTTPException(status_code=422, detail="Message is empty.")

        try:
            agent = get_agent(app)
        except RuntimeError as exc:
            return ChatResponse(
                error="missing_key",
                message=str(exc),
                retryable=False,
                count_before=0,
            )

        config = {"configurable": {"thread_id": thread_id}}
        if request.retry:
            count_before = (
                request.count_before
                if request.count_before is not None
                else _thread_message_count(agent, config)
            )
            count_now = _thread_message_count(agent, config)
            if count_now > count_before:
                payload = None
            else:
                payload = {"messages": [{"role": "user", "content": text}]}
        else:
            count_before = _thread_message_count(agent, config)
            payload = {"messages": [{"role": "user", "content": text}]}

        try:
            result = agent.invoke(payload, config)
        except Exception as exc:
            error_class = classify_error(exc)
            _log_error(error_class, exc)
            return ChatResponse(
                error=error_class,
                message=ERROR_MESSAGES[error_class],
                retryable=error_class in RETRYABLE_ERRORS,
                count_before=count_before,
            )

        all_messages = result.get("messages", []) if isinstance(result, dict) else []
        new_messages = all_messages[count_before:] or all_messages
        tools = _collect_tool_labels(new_messages)
        reply = _last_reply_text({"messages": new_messages}).strip()
        if not reply:
            reply = EMPTY_REPLY_TEXT
        return ChatResponse(reply=reply, tools=tools)

    @app.post("/api/plan", response_model=PlanResponse)
    def plan(request: PlanRequest):
        text = request.message.strip()
        if not text:
            raise HTTPException(status_code=422, detail="Message is empty.")

        try:
            planner = get_planner(app)
        except RuntimeError as exc:
            return PlanResponse(
                error="missing_key",
                message=str(exc),
                retryable=False,
            )

        try:
            result = planner.invoke(
                {"messages": [{"role": "user", "content": text}]}
            )
        except Exception as exc:
            error_class = classify_error(exc)
            _log_error(error_class, exc)
            return PlanResponse(
                error=error_class,
                message=ERROR_MESSAGES[error_class],
                retryable=error_class in RETRYABLE_ERRORS,
            )

        plan_data = _extract_plan(result)
        if plan_data is None:
            return PlanResponse(
                error="plan_failure",
                message=ERROR_MESSAGES["plan_failure"],
                retryable=False,
            )
        return PlanResponse(plan=plan_data)

    return app


app = create_app()
