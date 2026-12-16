# Student Helper Agent (LangChain v1)

## Setup
```
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env            # Windows: copy .env.example .env
# open .env and paste your OPENAI_API_KEY
```

## Run
```
python main.py       # chat agent
python planner.py    # structured StudyPlan demo
```

## Test
```
pytest tests/test_tools.py tests/test_config.py -v   # no API key needed
pytest -v                                            # includes live tests (needs key)
```
See SPEC.md for requirements.
