import pytest
from backend.tools import course_schedule, define_term, study_hours


def test_schedule_known():
    assert course_schedule.invoke({"course": "python"}) == "Mon & Wed, 7-9 PM"
    assert course_schedule.invoke({"course": "langchain"}) == "Sat, 3-6 PM"


def test_schedule_case_insensitive():
    assert course_schedule.invoke({"course": "PyThOn"}) == "Mon & Wed, 7-9 PM"


def test_schedule_unknown():
    assert course_schedule.invoke({"course": "java"}) == "Course not found"


def test_define_known_and_unknown():
    assert "tools in a loop" in define_term.invoke({"term": "Agent"})
    assert define_term.invoke({"term": "xyz"}) == "Not in glossary"


def test_study_hours():
    out = study_hours.invoke({"topics": 5, "hours_per_topic": 1.5})
    assert out == "7.5 hours in total"


def test_tools_have_descriptions():
    for t in (course_schedule, define_term, study_hours):
        assert t.description
