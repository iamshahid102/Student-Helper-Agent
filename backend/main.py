"""Chat with the Student Helper Agent. Type 'exit' to quit."""
from .agent import build_agent
from .utils import extract_text


def main():
    agent = build_agent()
    config = {"configurable": {"thread_id": "student-1"}}
    print("Student Helper Agent ready. Type 'exit' to quit.\n")
    while True:
        text = input("You: ").strip()
        if text.lower() in {"exit", "quit"}:
            print("Bye!")
            break
        if not text:
            continue
        result = agent.invoke(
            {"messages": [{"role": "user", "content": text}]}, config
        )
        print("Agent:", extract_text(result["messages"][-1].content), "\n")


if __name__ == "__main__":
    try:
        main()
    except RuntimeError as err:
        print(f"Setup error: {err}")
