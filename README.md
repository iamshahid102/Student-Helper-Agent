# Student Helper Agent (LangChain v1)

## Setup
```
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env            # Windows: copy .env.example .env
# open .env and paste your GOOGLE_API_KEY
cd frontend && npm install && cd ..
```

## Run
```
python main.py       # chat agent (CLI)
python planner.py    # structured StudyPlan demo
```

Web UI (React.js + FastAPI), two terminals:
```
# Terminal 1: backend
uvicorn server:app --port 8000

# Terminal 2: frontend
cd frontend
npm run dev
```
Open http://localhost:5173.

Test mode (no API key needed):
```
# Terminal 1 (Windows Git Bash)
UI_FAKE=1 uvicorn server:app --port 8000
# Terminal 2
cd frontend && npm run dev
```

## Test
```
pytest tests/test_utils.py tests/test_ui.py tests/test_tools.py tests/test_config.py -v
cd frontend && npm test
pytest -v                                            # includes live tests (needs key)
```
See SPEC.md and SPEC_UI.md for requirements.
