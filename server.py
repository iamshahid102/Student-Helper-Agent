"""Student Helper Agent - FastAPI backend for the React web UI."""
import os
import re
from functools import lru_cache
from types import SimpleNamespace

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from ui_helpers import tool_label
from utils import extract_text

EMPTY_REPLY_TEXT = "I did not get an answer. Please try again."


def is_fake_mode():
    return os.getenv("UI_FAKE") == "1"


def _config_thread_id(config):
    if isinstance(config, dict):
        return config.get("configurable", {}).get("thread_id")
    return None


class FakeAgent:
    """Stand-in chat agent used when UI_FAKE=1.

    It keeps simple in-memory history per thread_id so memory, tool chips,
    and New chat can be tested without an API key.
    """

    def __init__(self):
        self.threads = {}
        self.names = {}
        self.calls = []

    def _history(self, config):
        thread_id = _config_thread_id(config)
        return self.threads.setdefault(thread_id, [])

    def get_state(self, config=None):
        return {"values": {"messages": list(self._history(config))}}

    def invoke(self, payload, config=None):
        self.calls.append({"payload": payload, "config": config})
        thread_id = _config_thread_id(config)
        history = self._history(config)
        messages = payload.get("messages") if isinstance(payload, dict) else None
        text = extract_text(messages[-1].get("content")) if messages else ""
        history.append(SimpleNamespace(content=text))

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


@lru_cache(maxsize=1)
def _real_agent():
    """Build one real chat agent per server process (keeps InMemorySaver)."""
    from agent import build_agent

    return build_agent()


def get_agent(app):
    """Return the chat agent: a fake in test mode, else the cached real one."""
    if is_fake_mode():
        if app.state.fake_agent is None:
            app.state.fake_agent = FakeAgent()
        return app.state.fake_agent
    return _real_agent()


def _thread_message_count(agent, config):
    """Read the number of messages saved in the thread before this turn."""
    try:
        state = agent.get_state(config)
    except Exception:
        return 0
    values = getattr(state, "values", None)
    if values is None and isinstance(state, dict):
        values = state.get("values", state)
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


class ChatRequest(BaseModel):
    thread_id: str
    message: str


class ChatResponse(BaseModel):
    reply: str
    tools: list[str]


def create_app():
    app = FastAPI(title="Student Helper API")
    app.state.fake_agent = None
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
        return {"status": "ok", "fake_mode": is_fake_mode()}

    @app.post("/api/chat", response_model=ChatResponse)
    def chat(request: ChatRequest):
        thread_id = request.thread_id.strip()
        text = request.message.strip()
        if not thread_id:
            raise HTTPException(status_code=422, detail="Thread id is empty.")
        if not text:
            raise HTTPException(status_code=422, detail="Message is empty.")

        agent = get_agent(app)
        config = {"configurable": {"thread_id": thread_id}}
        count_before = _thread_message_count(agent, config)
        result = agent.invoke(
            {"messages": [{"role": "user", "content": text}]}, config
        )
        all_messages = result.get("messages", [])
        new_messages = all_messages[count_before:] or all_messages
        tools = _collect_tool_labels(new_messages)
        reply = _last_reply_text({"messages": new_messages}).strip()
        if not reply:
            reply = EMPTY_REPLY_TEXT
        return ChatResponse(reply=reply, tools=tools)

    return app


app = create_app()
