"""Student Helper Agent with memory."""
from langchain.agents import create_agent
from langgraph.checkpoint.memory import InMemorySaver

from .config import MODEL_NAME, check_api_key
from .tools import ALL_TOOLS

SYSTEM_PROMPT = """You are a friendly Agentic AI teacher.
Use the tools for timings, definitions and study hours.
Keep answers short and simple for beginners.
Reply in plain text only."""


def build_agent():
    check_api_key()
    return create_agent(
        model=MODEL_NAME,
        tools=ALL_TOOLS,
        system_prompt=SYSTEM_PROMPT,
        checkpointer=InMemorySaver(),
    )
