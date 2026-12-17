# SPEC: Student Helper Agent

## 1. Goal
A command-line AI agent (LangChain v1) that answers class timings, explains AI terms,
estimates study hours, and remembers the student during a conversation.
A second agent returns a typed `StudyPlan`.

## 2. Tech Stack
Python 3.10+, langchain>=1.0, langchain-google-genai (Gemini primary),
langchain-openai (optional), langgraph (InMemorySaver), pydantic,
python-dotenv, pytest.
Web UI: React.js (Vite) frontend + FastAPI/Uvicorn backend.

## 3. Functional Requirements
| ID  | Requirement | Acceptance criteria |
|-----|-------------|---------------------|
| FR1 | `course_schedule(course)` tool | "python" -> "Mon & Wed, 7-9 PM"; "langchain" -> "Sat, 3-6 PM"; case-insensitive; unknown -> "Course not found" |
| FR2 | `define_term(term)` tool | "agent" and "tool" defined; unknown -> "Not in glossary" |
| FR3 | `study_hours(topics, hours_per_topic)` tool | 5 topics x 1.5 h -> "7.5 hours in total" |
| FR4 | Agent via `create_agent` | Uses the 3 tools + teacher system prompt |
| FR5 | Short-term memory | `InMemorySaver` + `thread_id`; "What's my name?" returns the earlier name |
| FR6 | Chat CLI (`backend/main.py`) | Loop until `exit`/`quit`; friendly error if API key missing |
| FR7 | Structured output (`backend/planner.py`) | `response_format=StudyPlan`, read `structured_response` |

## 4. Non-Functional Requirements
- Secrets only in `.env` (git-ignored); `.env.example` is committed.
- Model configurable through `MODEL_NAME` env var (format `provider:model`).
- Tools and config testable WITHOUT an API key.
- Beginner-friendly, small files.
- Frontend and backend live in separate folders (`frontend/`, `backend/`).

## 5. Structure
```
backend/
  config.py     settings + API key check
  tools.py      3 @tool functions
  agent.py      build_agent()
  planner.py    StudyPlan + build_planner()
  main.py       chat loop
  server.py     FastAPI backend for the web UI
  utils.py      shared extract_text helper
  ui_helpers.py web UI helpers
frontend/       React.js (Vite) web UI
tests/          unit tests + optional live test
```

## 6. Test Plan
1. Unit tests (no key): tools + config.
2. Live test (needs key): agent calls tools and remembers name.
3. Manual test: 4 questions in `python -m backend.main`, then `python -m backend.planner`.
