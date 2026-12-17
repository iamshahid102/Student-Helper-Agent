"""Second agent: returns a typed StudyPlan (structured output)."""
from pydantic import BaseModel, Field
from langchain.agents import create_agent

from .config import MODEL_NAME, check_api_key
from .tools import study_hours


class StudyPlan(BaseModel):
    topics: list[str] = Field(description="Topics in order")
    hours_per_topic: float
    total_hours: float
    tip: str = Field(description="One motivating tip")


def build_planner():
    check_api_key()
    return create_agent(
        model=MODEL_NAME,
        tools=[study_hours],
        system_prompt="You create short study plans.",
        response_format=StudyPlan,
    )


if __name__ == "__main__":
    planner = build_planner()
    result = planner.invoke(
        {"messages": [{"role": "user",
                       "content": "Plan LangChain basics, 1 hour per topic"}]}
    )
    plan = result["structured_response"]
    print("Topics:", plan.topics)
    print("Hours per topic:", plan.hours_per_topic)
    print("Total hours:", plan.total_hours)
    print("Tip:", plan.tip)
