# Student Helper Agent (LangChain v1)

An AI study helper that answers class-time questions, explains AI terms, estimates study hours, remembers the student during a chat, and creates a typed study plan.

## Tech stack
- **Backend:** Python 3.10+, FastAPI, Uvicorn
- **Agent:** LangChain v1 + LangGraph (`InMemorySaver`)
- **Model:** Google Gemini by default (`google_genai:gemini-3.5-flash-lite`); OpenAI is optional
- **Frontend:** React.js (Vite)
- **Tests:** pytest, Vitest, React Testing Library

## Setup
```bash
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env            # Windows: copy .env.example .env
# open .env and add your GOOGLE_API_KEY
cd frontend && npm install && cd ..
```
Project folders: `backend/` holds the FastAPI server, CLI, agent, and planner; `frontend/` holds the React.js UI. Node.js and npm are needed for the React UI.

### API key note
- Gemini is the default provider. Set `GOOGLE_API_KEY` in `.env`.
- To use OpenAI instead, set `OPENAI_API_KEY` and `MODEL_NAME=openai:<model-name>` in `.env`.
- Anthropic is also supported with `ANTHROPIC_API_KEY` and `MODEL_NAME=anthropic:<model-name>`.

## Run

### CLI
```bash
python -m backend.main       # chat agent (CLI)
python -m backend.planner    # structured StudyPlan demo
```

### Web UI (React.js + FastAPI)
Open two terminals in the `student-helper` folder:
```bash
# Terminal 1: backend
uvicorn backend.server:app --host 127.0.0.1 --port 8000

# Terminal 2: frontend
cd frontend
npm run dev
```
Open http://localhost:5173 in your browser. The app runs locally only.

### Test mode (no API key needed)
```bash
# Terminal 1 (Windows Git Bash)
UI_FAKE=1 uvicorn backend.server:app --host 127.0.0.1 --port 8000

# Terminal 2
cd frontend
npm run dev
```
In test mode the page shows the banner "Test mode: fake agent" and uses a built-in fake agent and planner. No model call is made.

## Test
No-key automated tests:
```bash
pytest tests/test_utils.py tests/test_ui.py tests/test_tools.py tests/test_config.py -v
cd frontend && npm test
cd frontend && npm run build
```
Live test (needs a valid API key in `.env`):
```bash
pytest tests/test_live.py -v
```

## Manual checks
- MT1–MT21 are in `SPEC_UI.md` section 16.2.
- Run the security checklist in `SPEC_UI.md` section 14 (no key in page source, API responses, logs, or git).

See `SPEC.md` for agent requirements and `SPEC_UI.md` for web UI requirements.
