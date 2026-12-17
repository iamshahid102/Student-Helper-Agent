# SPEC_UI: Student Helper Agent — Chat Web UI

> Status: REVISED DRAFT (v2) — waiting for review. Do not start implementation until the owner writes "APPROVED".
> This spec adds a web UI on top of the existing CLI agent. The CLI (`main.py`) must keep working as before.
> Requirement IDs use the `UI-FR` prefix and match the style of `SPEC.md`.

---

## 1. Overview and Goals

**What we build:** A small chat web page that lets a student talk to the existing
Student Helper Agent from a browser. The page reuses `build_agent()` from `agent.py`
and `build_planner()` from `planner.py`. The agent logic stays almost the same.

**Users:** Students in an introductory AI class. They use the agent to:
- check class times,
- get a one-line meaning of an AI term,
- estimate study hours,
- get a typed study plan.

They are not developers. They do not read JSON, stack traces, or logs.

**What success looks like:**
1. A student can open the page, type a question, and get a short plain answer
   with no setup steps in the browser.
2. The agent remembers the student's name during the chat, and "New chat"
   clears that memory.
3. A study plan request shows a clean card: topics, hours per topic, total
   hours, and one tip.
4. When something breaks (missing key, invalid key, wrong model, rate limit,
   network), the student sees one friendly line that says what to do.
5. Everything fits on a laptop screen and on a 360 px phone screen.
6. The app runs locally only, and API keys never reach the browser.

### 1.1 Current state of the code (checked before this revision)

- `config.py`: `MODEL_NAME` from `.env` (default `google_genai:gemini-3.5-flash-lite`);
  `check_api_key()` raises `RuntimeError` with a clear message when a key is missing.
  Key names: `openai` -> `OPENAI_API_KEY`, `anthropic` -> `ANTHROPIC_API_KEY`,
  `google_genai` -> `GOOGLE_API_KEY`.
- `agent.py`: `build_agent()` creates a `create_agent` graph with 3 tools and an
  `InMemorySaver` checkpointer. Memory is keyed by `thread_id`. The system prompt
  has 3 lines and no plain-text line yet.
- `tools.py`: `course_schedule`, `define_term`, `study_hours`.
- `planner.py`: `build_planner()` returns a `StudyPlan` (`topics`,
  `hours_per_topic`, `total_hours`, `tip`) via `structured_response`. The planner
  has no checkpointer and no memory.
- `main.py`: CLI loop only. It prints `result["messages"][-1].content` directly.
- `tests/`: `test_tools.py`, `test_config.py`, `test_live.py`.

### 1.2 Findings (recorded, files not edited)

| ID | Finding | Fix plan |
|----|---------|----------|
| F1 | `utils.py` did not exist in the project folder. `main.py` did not import `extract_text`; it printed `result["messages"][-1].content` directly. | Create `utils.py` with `extract_text(content)` and update `main.py` and the backend (`server.py`) to use it. CLI printed behavior stays the same. Milestone M1. |
| F2 | `requirements.txt` had `langchain-google_genai>=1.0` (underscore) in the first review. The correct PyPI package for Gemini is `langchain-google-genai` (hyphen). The owner updated the file; it now lists `langchain-google-genai>=1.0`. | Rename done. For the React UI stack, add backend deps (`fastapi`, `uvicorn`) to `requirements.txt` and React/Vite deps in `frontend/package.json`. Milestone M1. |
| F3 | `SPEC.md` tech stack mentions `langchain-openai`, but the code default is Gemini and `requirements.txt` has the Gemini package. | Fix the tech stack text: Gemini (`langchain-google-genai`) primary, OpenAI (`langchain-openai`) optional. Milestone M5. |
| F4 | `.env.example` shows only `OPENAI_API_KEY` and OpenAI/Anthropic model examples. It has no `GOOGLE_API_KEY` or Gemini model example, but the default model needs `GOOGLE_API_KEY`. | Add `GOOGLE_API_KEY` and a Gemini `MODEL_NAME` example. Milestone M5. |
| F5 | `planner.py` has no checkpointer. | Accepted: planner stays stateless (D-OQ5). |
| F6 | `agent.py` system prompt has no plain-text line. | Add exactly one line: "Reply in plain text only." Milestone M2. |

---

## 2. Personas and Top 5 User Stories

| Persona | Who | Main need |
|---------|-----|-----------|
| P1: New student | First week in the course, uses a phone or laptop | Quick answers about class time and AI words |
| P2: Busy student | Plans study time before an exam | Fast study-hours estimate and a short plan |
| P3: Teacher / demo user | Shows the agent in class | A clean screen that shows memory and tool use |

**Top 5 user stories** (each is testable):
1. As a student, I want to ask "When is the Python class?" and see "Mon & Wed, 7-9 PM"
   in a short reply, so I know when to come.
2. As a student, I want the agent to remember my name in the same chat, so I do
   not repeat it.
3. As a student, I want to press "New chat" and start fresh, so old messages do
   not mix with a new topic.
4. As a student, I want to ask for a study plan and see a card with topics,
   hours, and a tip, so I can start studying at once.
5. As a student, I want a clear message when the key is missing, invalid, the
   model is wrong, the service is busy, or the internet is down, so I know what
   to do next.

---

## 3. Scope

### In scope (v1)
- One chat web page: header, message list, chat input, empty state.
- Chat with the existing `build_agent()` graph, using the same system prompt (plus
  one plain-text line) and tools.
- Full replies with a typing indicator. No streaming in v1.
- Memory per browser session via `thread_id`. "New chat" resets memory.
- Plain-language tool status chips (for example "Checked class schedule").
- Study plan mode via `build_planner()`, shown as a structured card.
- Empty state with 4 example prompt chips.
- Friendly error states: missing key, invalid key (401/403), model not found (404),
  rate limit (429), network error, other errors, and plan failure.
- [Try again] button for retryable errors, without duplicate user messages.
- Light and dark mode, following the system setting.
- Basic accessibility: keyboard use, readable contrast, clear labels.
- Small test suite that runs without an API key (fake agent and fake planner).
- Local run only: React.js frontend and Python API backend on localhost.

### Out of scope (later)
- Token-by-token streaming of replies (see "Later" in 8.2).
- User login, accounts, or profiles.
- Saved chat history on disk or in a database; chat history list in a sidebar.
- Editing the course schedule or glossary from the UI.
- File upload, voice input, speech output.
- Public deployment, HTTPS, containers, auth.
- Non-English UI, right-to-left layout.
- Analytics, telemetry, feedback ratings.
- Full WCAG 2.1 AA audit and screen reader testing with NVDA or Narrator.
- Extra ARIA beyond 10.2 (for example rich screen-reader descriptions for the plan card).
- Mobile app (native).

---

## 4. Decisions

All open questions from the first draft (OQ1–OQ12) are answered here. The design
choices D1–D13 from the first draft are kept and updated. These are fixed for v1.

### 4.1 Answers to the first-draft Open Questions

| ID | Topic | Decision |
|----|-------|----------|
| D-OQ1 | `utils.py` and `extract_text` | `utils.py` did not exist (F1). Create `utils.py` with `extract_text(content)` there, **not** in `ui_helpers.py`. `main.py` and the API backend (`server.py`) both import it from `utils.py`. Shared function, one copy. |
| D-OQ2 | UI stack | Approved: React.js frontend (Vite) with a Python 3 FastAPI backend. Streamlit is removed. Add `fastapi` and `uvicorn` to `requirements.txt`, and React/Vite deps to `frontend/package.json` in M1. |
| D-OQ3 | Plan mode entry | Approved: explicit "Study plan" button (D5-A). |
| D-OQ4 | Streaming | No streaming in v1. Use a full reply with a typing indicator. Streaming is under "Later" (8.2). |
| D-OQ5 | Planner memory | Planner stays stateless: one-shot, no chat history. |
| D-OQ6 | Memory cleanup | Approved as is. Old threads stay in `InMemorySaver` until the server stops. "New chat" does not delete old thread memory. |
| D-OQ7 | Refresh behavior | Approved: page refresh = new empty chat (new `thread_id`). |
| D-OQ8 | Deployment | Local only on localhost. No public deployment in v1. |
| D-OQ9 | Model providers | Gemini (`google_genai`) is primary. OpenAI is optional. F2 (package name) is already fixed in `requirements.txt`. FastAPI/uvicorn and React/Vite deps are added in M1. F3 (`SPEC.md`) and F4 (`.env.example`) are fixed in M5. |
| D-OQ10 | Language | English UI labels only. |
| D-OQ11 | System prompt line | Approved: add exactly one line, `Reply in plain text only.`, as the fourth line of `SYSTEM_PROMPT` in `agent.py`. Exact prompt shown in 17.2. |
| D-OQ12 | Example prompts | The 4 example prompts in 7.7 are approved. |

### 4.2 Design choices

| ID | Choice | Decision |
|----|--------|----------|
| D1 | Sidebar | No sidebar. Top bar holds the app title, "Study plan", and "New chat" (7.1). |
| D2 | User bubble alignment | All bubbles left-aligned with visible role labels "You" and "Assistant" (7.2). |
| D3 | Input control | Framework chat input pinned at the bottom; Enter sends; built-in icon send button is accepted (7.3). |
| D4 | Study plan display | Styled card built from the typed `StudyPlan` object (7.6). |
| D5 | Plan mode entry | Explicit "Study plan" toggle button (7.9). |
| D6 | Tool details | Friendly chips only; no raw tool arguments or outputs in chat (7.5). |
| D7 | Reply display | Full reply only in v1. Streaming is "Later" (8.2). |
| D8 | Error text source | Fixed messages chosen by one small helper `classify_error` (8.4). |
| D9 | Theme control | Follow system via CSS `prefers-color-scheme`; no custom toggle in v1 (9.4). |
| D10 | `thread_id` storage | Session state only (13). |
| D11 | Try again with checkpointer | Inspect thread state, then resume without re-adding the user message if it was saved; otherwise resend normally (8.5). |
| D12 | When [Try again] shows | Only for rate limit (429), network error, and other model errors. Not for missing key, invalid key (401/403), model not found (404), or plan failure (8.4). |
| D13 | Plan mode rule | Plan mode turns **OFF** after a successful plan. Plan mode stays **ON** after any error, so the user can retry (7.9, 8.3, 8.4). |

---

## 5. Information Architecture and Screens

The app has **one main screen** (Chat) and several states that replace parts of it.
There is no page navigation and no URL routing.

```
App
├── Test-mode banner (only when UI_FAKE=1)
├── Header: title | [Study plan] | [New chat]
├── Empty state (shown when messages == 0)
│     └── Welcome text + 4 example prompt chips
├── Message list (shown when messages > 0)
│     ├── User message bubble
│     ├── Assistant message bubble (+ tool status chips)
│     ├── Study plan card (assistant content type: plan)
│     ├── Loading indicator (while a reply runs)
│     └── Error bubble (+ [Try again] when allowed)
└── Input bar (fixed at bottom): chat input with built-in send icon
```

| Screen / state | When shown | Main elements |
|----------------|------------|---------------|
| Chat — empty | Session start, after "New chat", or after page refresh | Welcome text, 4 chips, input, "New chat" disabled |
| Chat — active | At least one message | Bubbles, tool chips, input, "New chat" enabled |
| Study plan card | Planner returns a valid `StudyPlan` | Title, numbered topics, hours per topic, total hours, tip |
| Error — setup | Required key missing (`check_api_key()` raises) | Setup panel, chat input disabled |
| Error — runtime | Invalid key, model not found, rate limit, network, other | Inline error bubble, [Try again] only when allowed |
| Error — plan failure | Planner returns no valid `StudyPlan` | Inline error bubble, no card, plan mode stays ON |
| Loading | Model call in progress | Typing indicator with text, chat input disabled |

---

## 6. Wireframes

### 6.1 Desktop (>= 1024 px)

```
+------------------------------------------------------------------------+
|  Student Helper                          [ Study plan ]   [ New chat ]  |
+------------------------------------------------------------------------+
|                                                                        |
|     +--- Empty state (first visit) ---+                               |
|     |  Hi! I am your study helper.    |                               |
|     |  Ask me about class times, AI   |                               |
|     |  terms, or study hours.         |                               |
|     |                                 |                               |
|     |  [ When is the Python class? ]  |                               |
|     |  [ What is a tool?         ]    |                               |
|     |  [ 5 topics x 1.5 hours?   ]    |                               |
|     |  [ Make a study plan       ]    |                               |
|     +---------------------------------+                               |
|                                                                        |
+------------------------------------------------------------------------+
|  [ Type your question...                                  (send icon) ] |
+------------------------------------------------------------------------+
```

```
+------------------------------------------------------------------------+
|  Student Helper                          [ Study plan ]   [ New chat ]  |
+------------------------------------------------------------------------+
|                                                                        |
|  + You ---------------------------------------------------------+      |
|  | Hi, I'm Ali. When is the LangChain class?                   |      |
|  +-------------------------------------------------------------+      |
|                                                                        |
|  + Assistant ---------------------------------------------------+      |
|  | ( Checked class schedule )                                  |      |
|  | The LangChain class is on Sat, 3-6 PM.                      |      |
|  +-------------------------------------------------------------+      |
|                                                                        |
|  + You ---------------------------------------------------------+      |
|  | What's my name?                                             |      |
|  +-------------------------------------------------------------+      |
|                                                                        |
|  + Assistant ---------------------------------------------------+      |
|  | Your name is Ali.                                           |      |
|  +-------------------------------------------------------------+      |
|                                                                        |
|  | Assistant is thinking...                                    |      |
|                                                                        |
+------------------------------------------------------------------------+
|  [ Ask about class times, terms, or study hours...        (send icon) ] |
+------------------------------------------------------------------------+
```

### 6.2 Study plan card

```
+--------------------------------------------------------------+
|  Study plan                                                  |
|                                                              |
|  Topics                                                      |
|   1. What is an agent?                                       |
|   2. Tools in LangChain                                      |
|   3. Build a small agent                                     |
|                                                              |
|  Hours per topic: 1                                          |
|  Total hours:     3                                          |
|                                                              |
|  Tip: Start with one small tool, then add more.              |
+--------------------------------------------------------------+
```

### 6.3 Error states

```
+ Assistant ----------------------------------------------------+
|  [!] The AI service is busy right now (rate limit).          |
|      Wait a few seconds and try again.                       |
|      [ Try again ]                                           |
+--------------------------------------------------------------+
```

```
+ Assistant ----------------------------------------------------+
|  [!] The model name was not found. Check MODEL_NAME in       |
|      your .env file.                                         |
+--------------------------------------------------------------+  (no Try again)
```

```
+--- Setup needed ----------------------------------------------+
|  [!] OPENAI_API_KEY is not set.                              |
|      Copy .env.example to .env and add your key.             |
|      Then restart the app.                                   |
+--------------------------------------------------------------+
|  [ Type your question...                      (send icon) ]  |  <-- disabled
+--------------------------------------------------------------+
```

### 6.4 Mobile (360 px wide)

```
+--------------------------------------+
| Student Helper                       |
|          [ Study plan ]  [ New chat ]|   <- header wraps to 2 lines
+--------------------------------------+
| + You -----------------------------+ |
| | When is the Python class?        | |
| +----------------------------------+ |
|                                      |
| + Assistant -----------------------+ |
| | ( Checked class schedule )       | |
| | Python is on Mon & Wed, 7-9 PM.  | |
| +----------------------------------+ |
|                                      |
|  (scrolls vertically)                |
+--------------------------------------+
| [ Ask a question...      (send) ]    |   <- pinned bottom
+--------------------------------------+
```

Mobile rules:
- The chat column uses the full width minus 8 px on each side.
- Header buttons keep their text labels; they wrap to a second line if needed.
- The study plan card stacks vertically (no side-by-side columns).
- The chat input stays at the bottom; the message list scrolls.

---

## 7. Detailed UI Components

### 7.1 Header / top bar
- Left: app title "Student Helper" (page heading level 1).
- Right: "Study plan" button (toggle) and "New chat" button.
- Stays visible at the top while messages scroll.
- No sidebar (D1).

### 7.2 Message bubbles
- User message: visible label "You", bubble with accent-tinted background.
- Assistant message: visible label "Assistant", bubble with neutral background.
- All bubbles are left-aligned (D2).
- Bubble max width: 760 px on desktop; full width on mobile.
- Text is left-aligned, line height 1.5, long words wrap (no horizontal scroll).

### 7.3 Input box
- React input box pinned at the bottom; placeholder:
  "Ask about class times, terms, or study hours...".
- The input has an **icon send button** (no text), built in React.
  v1 uses this icon button (D3). There is no separate "Send" text button.
  Give the icon an accessible name and tooltip "Send message" (UI-FR27).
- Pressing Enter sends.
- Empty or whitespace-only messages do not send.
- While a reply runs, the whole chat input is disabled. A second send is not
  possible.
- When plan mode is on, the placeholder changes (7.9).

### 7.4 Loading / typing indicator
- Shown as the last item in the message list while a model call runs.
- Text: "Assistant is thinking...". Optional pulsing dots use CSS only; under
  `prefers-reduced-motion` they stay still (UI-FR31).
- Removed when the reply, plan card, or error appears.
- The chat input is disabled during this time.

### 7.5 Tool status chips
- Small rounded labels shown **inside** the assistant message, above the answer.
- Tool name to label map (one helper function, easy to change):

| Tool name | Visible label |
|-----------|---------------|
| `course_schedule` | Checked class schedule |
| `define_term` | Looked up a term |
| `study_hours` | Calculated study hours |
| anything else | Used a helper tool |

- One chip per tool call in that turn, deduplicated by label.
- Raw arguments, tool JSON, and tool output text are **never** shown in chat.
- Chips are text, not color-only indicators.

### 7.6 Study plan card
- Rendered from a validated `StudyPlan` object, not from raw text (D4).
- Fields, in this order:
  1. Title line: "Study plan".
  2. "Topics": numbered list (`topics`).
  3. "Hours per topic": number (`hours_per_topic`).
  4. "Total hours": number (`total_hours`).
  5. "Tip": one line (`tip`).
- Numbers show up to 2 decimal places with trailing zeros trimmed
  (for example `3`, `1.5`, `7.5`).
- Empty `topics` (0 items): show "No topics were suggested. Try naming the topics."
- Card has a heading ("Study plan") and the topics use a real list.

### 7.7 Example prompt chips (empty state)
- 4 chips shown only when the chat has no messages (approved, D-OQ12):
  1. "When is the Python class?"
  2. "What is a tool?"
  3. "I have 5 topics, 1.5 hours each. How much time do I need?"
  4. "Make a study plan for LangChain basics, 1 hour per topic"
- Each chip is a button with the full prompt as label. A click sends the prompt
  as a user message and starts the chat.
- Chip 4 turns plan mode on and sends its text to the planner (8.3).
- Chips disappear after the first message and come back after "New chat".
- Chips wrap on mobile; never scroll horizontally.

### 7.8 "New chat" button
- In the header, always visible.
- Disabled when the chat is empty (no messages, no error).
- Enabled when there is at least one message or an error bubble.
- On click: clear visible messages, clear last error, clear retry state, turn plan
  mode OFF, create a new `thread_id`, show the empty state. Input gets focus
  (UI-FR26). No confirmation dialog in v1.

### 7.9 "Study plan" button
- In the header. A toggle button: the active state uses text and border/fill,
  not color only.
- When active, the input placeholder changes to:
  "Describe your plan, e.g. 'Plan LangChain basics, 1 hour per topic'".
- Rule (D13): plan mode turns **OFF** after a successful plan, and stays **ON**
  after any error (plan failure or model error), so the user can retry.
- While a plan request runs, the toggle stays ON and is disabled.

### 7.10 Test-mode banner
- If the environment variable `UI_FAKE=1` is set, the app uses a built-in fake
  chat agent and fake planner instead of the real ones.
- A visible banner at the top says: "Test mode: fake agent".
- Default is off. Real runs never show the banner.

---

## 8. UX Behavior

### 8.1 How tool usage is shown
- The UI reads the messages returned by the agent for this turn and finds the
  tool calls made in this turn.
- For each tool call, show the friendly chip (7.5) inside the assistant bubble,
  above the answer text (D6).
- No "Details" panel in v1.
- If a tool returns `"Course not found"` or `"Not in glossary"`, the agent replies
  in plain words. The UI does not rewrite that text.

### 8.2 Reply display (full reply only)
- Decision D7 / D-OQ4: v1 shows a full reply with a typing indicator. No
  token-by-token streaming.
- Flow: user sends -> user bubble appears -> "Assistant is thinking..." shows,
  input disabled -> the complete assistant bubble (chips + text) appears once ->
  indicator removed, input enabled.
- The final assistant message appears once. No duplicated text.
- If the reply text is empty, show: "I did not get an answer. Please try again."
- **Later (not v1):** streaming text as it arrives, with a fallback to full reply.
  Streaming must keep all v1 rules: no duplicated text, tool steps hidden,
  indicator removed only at the end.

### 8.3 Study plan flow
1. User clicks "Study plan" (or chip 4). The toggle shows active; the placeholder
   changes. Chip 4 sends its text at once.
2. User types a request and sends it.
3. The user bubble appears; the loading indicator shows; the chat input is disabled.
4. The UI calls the planner with that user text only (no chat history; planner
   is stateless).
5. **Success:** `structured_response` is a valid `StudyPlan`. Show the plan card;
   remove the indicator; plan mode turns **OFF**; chat input is enabled.
6. **Plan failure:** `structured_response` is missing or invalid. Show the error
   bubble: "I could not make a plan from that request. Try naming the topics and
   hours per topic." Show no card and no [Try again] button. Plan mode stays **ON**.
   Chat input is enabled so the user can edit and send again.
7. **Model error during a plan request:** show the error bubble from 8.4. Show
   [Try again] only for rate limit, network, or other model errors. Plan mode
   stays **ON**. [Try again] calls the planner again with the same text.
8. Plan requests and results appear in the message list. The chat agent's memory
   is not changed by any plan request, success or failure.

### 8.4 Error messages

All errors: plain text, no stack trace, no raw provider payload, no API key value.
Use the pattern: **what happened + what to do**.

| Case | When detected | User-visible text (exact) | Controls | Plan mode after |
|------|---------------|---------------------------|----------|-----------------|
| Missing API key | `check_api_key()` raises `RuntimeError` before chat starts | The exact message from `check_api_key()` (for example "OPENAI_API_KEY is not set. Copy .env.example to .env and add your key.") on one line, then "Then restart the app." on the next line | Setup panel replaces the chat in v1; chat input disabled; no [Try again] | Off (no chat yet) |
| Invalid API key (401/403) | Model call error with status 401 or 403, or an invalid-key message (class `invalid_key`) | "The API key looks invalid. Check the key in your .env file and restart the app." | Error bubble only; no [Try again]; input stays enabled | Stays ON if it was ON |
| Model not found (404) | Model call error with status 404, or a model-not-found message (class `model_not_found`) | "The model name was not found. Check MODEL_NAME in your .env file." | Error bubble only; no [Try again]; input stays enabled | Stays ON if it was ON |
| Rate limit (429) | Model call error with status 429, or rate-limit/quota text (class `rate_limit`) | "The AI service is busy right now (rate limit). Wait a few seconds and try again." | Error bubble + [Try again] | Stays ON if it was ON |
| Network error | Connection error, DNS error, timeout, or similar (class `network`) | "I cannot reach the AI service. Check your internet connection and try again." | Error bubble + [Try again] | Stays ON if it was ON |
| Other model error | Any other exception during a model call (class `generic`) | "Something went wrong while getting the answer. Try again. If it keeps failing, restart the app." | Error bubble + [Try again] | Stays ON if it was ON |
| Study plan failure | Planner returns no valid `StudyPlan` | "I could not make a plan from that request. Try naming the topics and hours per topic." | Error bubble only; no card; no [Try again]; input enabled | Stays ON |

Error rules:
- The user's failed message stays visible so the context is clear.
- No assistant text reply is added to visible history for a failed turn.
- In chat mode, retry does not add a second copy of the user message to the agent's
  thread memory (8.5).
- [Try again] is offered only when the case allows it (D12). For invalid key and
  model not found, the fix is in `.env` plus an app restart, so a retry button
  would not help.
- Error bubbles start with "[!]" and use text, not color alone.
- Detailed error text goes to the server console only, after key scrubbing
  (Section 14). Never print the key.
- If an error happens during a plan request, the plan failure, error bubble, and
  plan mode rules above apply.

**Error classifier (`classify_error`) — check in this order:**

| Priority | Match | Class |
|----------|-------|-------|
| 1 | HTTP status 401 or 403; or text contains an invalid-key phrase such as "invalid api key", "api key not valid", "API_KEY_INVALID", "incorrect api key", "authentication" | `invalid_key` |
| 2 | HTTP status 404; or text contains "model" and one of "not found", "does not exist", "is not found" | `model_not_found` |
| 3 | HTTP status 429; or text contains "429", "rate limit", "quota", "resource exhausted", "too many requests" | `rate_limit` |
| 4 | Exception is a connection/timeout error; or text contains "connection", "timeout", "timed out", "getaddrinfo", "dns", "network", "unreachable", "failed to establish" | `network` |
| 5 | Anything else | `generic` |

Notes:
- Read the status code from the exception when a status code exists; else use text.
- Match is case-insensitive on the error text.
- `classify_error` is a small pure function with unit tests (Section 16).
- Missing API key is handled before a model call (`check_api_key`) and is not
  part of `classify_error`.

### 8.5 Try again and saved memory

**Problem:** When a chat turn fails, the `InMemorySaver` checkpointer may already
have saved the failed user message in the thread (state is saved before the model
node runs). If [Try again] simply calls `invoke` with the same user message again,
the model's memory gets the same question twice.

**Rule:** [Try again] must not add a second copy of the user message to the
thread, and must not add a second visible user bubble.

**Options:**

| | Option A: Inspect state, then resume or resend | Option B: Start a fresh thread on retry |
|---|---|---|
| How | Before the first call, read the thread message count with `agent.get_state(config)` (`count_before`). On retry, read the count again (`count_now`). If `count_now > count_before`, the failed turn saved state: call `agent.invoke(None, config)` to continue from the saved checkpoint without adding the message. If `count_now == count_before`, nothing was saved: call `agent.invoke` with the user message as usual. | On failure, throw away the failed thread. On retry, create a new `thread_id` and call `agent.invoke` with the user message once. |
| Pros | No duplicate in memory; earlier memory stays; same `thread_id`; works for failures after tool calls too (count goes up). | Very simple; no reliance on resume behavior; no duplicates. |
| Cons | Relies on "invoke with `None` resumes from the saved checkpoint" in the installed LangGraph version. Must be tested early. | Loses earlier memory in that chat (name, etc.). Old thread stays in memory until server stops. |

**Recommended: Option A.**
- Fallback: if a live check in M3 shows that `invoke(None, config)` does not
  resume reliably, switch to Option B for v1 and record it in the change log.
- The UI stores `count_before` for the last failed turn only. A successful reply
  or "New chat" clears it.
- In plan mode there is no thread memory and the planner is stateless. [Try again]
  in plan mode simply calls the planner again with the same text; no duplicate
  issue exists.
- On success after retry: remove the error bubble, show the reply or card, keep
  the single user bubble. On failure again: keep one error bubble (update its
  text), keep the single user bubble, and apply the same rule on the next click.
- The automated retry test uses a fake agent that saves the user message to its
  fake state before raising a network error (Section 16).

### 8.6 Empty state
- Welcome line: "Hi! I am your study helper. Ask me about class times, AI terms,
  or study hours."
- The 4 example chips (7.7).
- "New chat" is disabled.
- Shown on first load, after "New chat", and after page refresh.

### 8.7 Sending a message (happy path)
1. User types and presses Enter (or clicks the send icon).
2. The user message is added to the visible list as one user bubble. Input clears.
3. Before the call, the UI reads `count_before` for the thread (for retry safety).
4. Loading indicator appears; chat input is disabled.
5. The agent runs with the session `thread_id`.
6. Tool chips and the plain-text reply appear together as one assistant message.
   The reply text comes from `extract_text(...)` in `utils.py`.
7. Loading indicator is removed; chat input is enabled.

### 8.8 Long conversations
- The message list scrolls to the newest message after each reply (smooth scroll
  except under reduced motion).
- No pagination or trimming in v1.
- Long replies wrap inside the bubble; the page never scrolls sideways.

---

## 9. Visual Design

### 9.1 Color palette

| Token | Light | Dark | Use |
|-------|-------|------|-----|
| `bg` | `#FFFFFF` | `#0F1419` | Page background |
| `surface` | `#F4F6F8` | `#1A2129` | Cards, header, assistant bubble |
| `text` | `#1B1F24` | `#E6EAF0` | Body text |
| `text-muted` | `#5B6472` | `#A3AEBD` | Labels, placeholders, hints |
| `accent` | `#1F4E9C` | `#7AB0FF` | Primary buttons, active toggle, links |
| `on-accent` | `#FFFFFF` | `#0B1A2E` | Text on primary buttons |
| `user-bubble` | `#E8F0FE` | `#1E2E45` | User message bubble background |
| `chip-bg` | `#EAF2FF` | `#1E2E45` | Tool chip background |
| `chip-text` | `#143D7A` | `#BBD6FF` | Tool chip text |
| `error-bg` | `#FDECEA` | `#3A1A17` | Error bubble background |
| `error-text` | `#8A1C13` | `#FFB4AB` | Error text, error prefix |
| `border` | `#D5DBE3` | `#2C3743` | Bubble outline, dividers, input border |
| `focus` | `#1F5FBF` | `#9CC4FF` | Keyboard focus ring |
| `banner-bg` | `#FFF4CE` | `#3A2F12` | Test-mode banner background |
| `banner-text` | `#5C4400` | `#FFE08A` | Test-mode banner text |

Contrast rules:
- Body and muted text on their background: at least 4.5:1.
- Text on buttons, chips, and bubbles: at least 4.5:1.
- Borders, focus rings, and button outlines against adjacent colors: at least 3:1.
- Error, active, and banner states use text or prefix, not color alone.
- Verify the final theme with a contrast checker before sign-off (MT14).

### 9.2 Typography
- Font stack: `system-ui, "Segoe UI", Roboto, Helvetica, Arial, sans-serif`.
- No web-font download in v1 (fast and works offline).
- Base body: 16 px, line height 1.5.
- Small text (labels, chips, hints): 14 px, line height 1.4.
- Card title / section heading: 20 px, semibold.
- Page title: 24 px, semibold.
- Max line length in bubbles: about 70 characters (chat column max 760 px).
- Text can zoom to 200% without loss of content or function.

### 9.3 Spacing and layout
- 4 px spacing grid: use 4, 8, 12, 16, 24, 32 px.
- Page padding: 16 px mobile, 24 px desktop.
- Gap between bubbles: 12 px; inside a bubble: 12 px 16 px.
- Chat column: centered, max width 760 px on desktop.
- Input bar: full width, pinned bottom, 16 px padding desktop, 8 px mobile.
- Button height: at least 40 px; touch targets at least 40 x 40 px.
- Rounded corners: 12 px bubbles, 8 px buttons and chips, 16 px plan card.
- Breakpoints: mobile < 640 px, tablet 640–1023 px, desktop >= 1024 px.

### 9.4 Light and dark mode
- Default: follow the operating system / browser preference via CSS
  `prefers-color-scheme` (D9).
- No custom toggle in v1.
- All colors come from the palette tokens above in both modes.
- No pure black or pure white text on the opposite extreme.

---

## 10. Accessibility (Basics)

v1 keeps accessibility to the basics. This is not a full WCAG 2.1 AA claim.
React builds the page structure (the DOM), and we own the markup and CSS, so
focus control, ARIA roles, and reduced motion are required in v1.

### 10.1 Basics in v1 (must pass)
- **Keyboard:** every control (chips, "Study plan", "New chat", chat input, send
  icon, "Try again") is reachable with Tab in a logical order and has a visible
  focus indicator. Buttons work with Enter and Space. Enter sends from the chat
  input. No custom single-key shortcuts.
- **Readable contrast:** all text meets 4.5:1 (3:1 for large text, borders, and
  focus rings) in light and dark mode. Checked with a contrast tool (MT14).
- **Clear labels:** one page heading `h1` "Student Helper"; visible "You" and
  "Assistant" labels on messages; visible text on header and error buttons
  ("New chat", "Study plan", "Try again"); errors start with "[!]"; the loading
  indicator shows its text; the icon-only send button has the accessible name
  and tooltip "Send message".
- **Zoom and reflow:** at 200% zoom and 360 px width, content stacks and no text
  is cut off; no horizontal scroll.

### 10.2 Required details in v1
- **Focus control:** the chat input has focus on first load, after "New chat",
  and after a reply.
- **ARIA details:** the send icon has accessible name "Send message", the typing
  indicator is a polite status region (`role="status"`, `aria-live="polite"`),
  and error bubbles use `role="alert"`.
- **Reduced motion:** typing dots and smooth scroll stop under
  `prefers-reduced-motion: reduce`.

### 10.3 Known browser limits (accepted in v1)
- No known limit is accepted. If a real browser quirk appears during testing,
  record it here with the workaround.

### 10.4 Later (out of scope for v1)
- Screen reader testing with NVDA or Narrator.
- Full WCAG 2.1 AA audit and fixes.
- Rich ARIA for the plan card and message list beyond basic headings and lists.
- Custom keyboard shortcuts.

---

## 11. Content Rules

These rules apply to all text the UI shows.

1. **Plain text only.** The UI extracts text from model messages with
   `extract_text(content)` from `utils.py` before display. If `content` is a
   list of content blocks, join only the blocks with text (`type == "text"`) in
   order and ignore others. Example: `[{"type": "text", "text": "Hello"}]`
   shows as `Hello`. `main.py` uses the same function for CLI output.
2. **No raw JSON, dicts, or block lists.** The screen never shows `{...}`,
   `[...]`, `content_blocks`, or Python repr strings to the user.
3. **No tool internals.** Tool arguments and raw tool results stay hidden
   (chips only, 7.5).
4. **Study plan is a card,** not JSON or a wall of text.
5. **Short and friendly.** The system prompt asks for short, simple answers and
   adds one line: "Reply in plain text only." (D-OQ11). The UI shows the full
   reply; no silent cutting.
6. **Friendly error voice.** Say what happened and what to do. No blame words.
   Use the exact texts in 8.4.
7. **Consistent labels.** "You" and "Assistant" on messages. Buttons: "New chat",
   "Study plan", "Try again".    The input placeholder from 7.3 or 7.9. The send
   icon uses the accessible name and tooltip "Send message".
8. **No secrets or internal paths** in any visible text. Error messages never
   show server file paths, stack traces, or API key values.
9. **Unicode and mixed input.** Arabic or other Unicode text in user messages
   must display correctly. UI labels stay in English in v1.
10. **Empty input or reply.** Empty or whitespace input is not sent. An empty
    model reply shows: "I did not get an answer. Please try again."

---

## 12. Technical Approach

**Decision (D-OQ2): React.js frontend (Vite) + Python 3 FastAPI backend.**
Streamlit is replaced by React.js for the UI. React runs in the browser and
talks to a small local FastAPI server that owns the LangChain agent, planner,
and API key. This section keeps the comparison for the record.

| | Option A: React.js + FastAPI (chosen) | Option B: Streamlit | Option C: Gradio |
|---|---|---|---|
| Language | Python backend + JS/JSX/CSS frontend | Pure Python | Pure Python |
| Chat UI out of the box | Build it in React | Built-in chat components | Built-in `ChatInterface` |
| Fit with beginner project | Medium: frontend + backend folders | High: one `app.py` | High: one `app.py` |
| Session state | React component state + browser `crypto.randomUUID()` | `st.session_state` | `gr.State` |
| Accessibility defaults | We control DOM, roles, and focus in React | Good defaults | Good defaults |
| Tests without a browser | `pytest` API tests + `Vitest` + React Testing Library | `AppTest` | Limited |
| Extra deps to add | `fastapi`, `uvicorn`; React, Vite, Vitest | `streamlit` | `gradio` |

**Minimal changes to existing code (allowed, keep tiny):**
1. `utils.py` (new): `extract_text(content)` shared by `main.py` and `server.py`.
2. `main.py` (small edit): import `extract_text` from `utils.py` and print
   `extract_text(result["messages"][-1].content)`. Same CLI behavior as before.
3. `agent.py` (small edit): add the fourth system prompt line
   `Reply in plain text only.`
4. `requirements.txt` (edit): add `fastapi` and `uvicorn` (minimum versions
   pinned at install time). Remove `streamlit`. The Gemini package name is
   already correct (`langchain-google-genai`).
5. `server.py` (new): FastAPI backend. Endpoints for chat and plan calls. Holds
   the cached agent and planner; returns reply text, tool chip labels, plan data,
   or an error class. Never returns raw exceptions or keys.
6. `ui_helpers.py` (new): `tool_label`, `classify_error`, `format_hours`.
   **No** `extract_text` here (D-OQ1).
7. `frontend/` (new): React.js app built with Vite (see 17.3).
8. `tests/test_utils.py`, `tests/test_ui.py` (new): backend/API tests with fake
   agent and planner. `frontend/src/*.test.jsx` (new): React component tests.
9. `README.md` (edit): add "Run the web UI", env vars, test commands.
10. `SPEC.md` (edit): fix tech stack package names (F3).
11. `.env.example` (edit): add `GOOGLE_API_KEY` and Gemini example (F4).
12. Do **not** change `tools.py`, `config.py`, or `planner.py` logic.

**How the UI uses the agent:**
- The FastAPI backend creates one chat agent per server process (cached in app
  state) so the `InMemorySaver` persists across requests. The planner can be
  created per call or cached the same way (it is stateless).
- On each send, React calls `POST /api/chat` with
  `{"thread_id": current_thread_id, "message": text}`. The backend calls
  `agent.invoke({"messages": [{"role": "user", "content": text}]}`,
  `{"configurable": {"thread_id": thread_id}})`.
- In plan mode, React calls `POST /api/plan` with `{"message": text}` only. The
  backend calls `build_planner()` with no history.
- Retry uses the state-aware rule in 8.5 on the backend.
- Both agents come from one small loader in `server.py` that returns the real
  objects, or fakes when `UI_FAKE=1` (7.10). Tests replace this loader with fakes
  or override the FastAPI dependency.
- Keep display messages in React state as a list of typed entries:
  `{"role": "user" | "assistant", "kind": "text" | "plan" | "error", "text": ...,
  "tools": [...], "plan": StudyPlan | null}`.
- Only read the messages produced in this turn to build chips and the visible
  reply. Use `extract_text` for all reply text. Display text is rendered as a
  React text node (auto-escaped), never as raw HTML.

---

## 13. Data and Session Handling

- **`thread_id`:** generated with `crypto.randomUUID()` once when the React chat
  page loads. Stored in React state only (D10), not in cookies or local storage.
  Format: `web-<uuid4>`.
- **Session scope:** one browser tab is one session. Page refresh starts a new
  session, a new `thread_id`, and an empty chat (D-OQ7).
- **Two tabs:** different `thread_id`s, so memory is separate.
- **New chat:** clears visible messages, errors, retry state, and turns plan mode
  off; creates a new `thread_id`. Old threads stay in the agent's in-memory
  checkpointer until the server stops (D-OQ6). No disk, no way to reach them
  again from the UI.
- **Planner:** stateless. Each plan request sends only the current user text to
  `build_planner()`. No `thread_id`, no history (D-OQ5).
- **No disk storage:** no chat logs, no saved sessions, no cookies. Server
  restart clears backend memory.
- **In-memory only:** chat history lives in React state and `InMemorySaver` in
  server RAM.
- **Server restart while a page is open:** the old `thread_id` has no memory.
  The chat keeps working with the same id; the agent just will not remember
  earlier turns. Accepted for v1; no special error.

---

## 14. Security

- **Keys only in `.env`.** `config.py` loads `.env` on the server. `.env` stays
  in `.gitignore`. `.env.example` has placeholders only.
- **Keys never reach the browser.** All model calls run in the Python FastAPI
  server. No API key, and no provider URL containing a key, is placed in HTML,
  React bundles, API responses, visible text, or error text.
- **Keys never go to logs.** UI error handling logs only the error class and a
  short safe message. Before logging, a scrubber replaces any known key value
  from the environment with `***`. Never print the environment or config.
- **Do not display raw exceptions.** The API returns only an error class and
the fixed message from 8.4. The raw exception goes to the server console after
scrubbing.
- **Do not echo secrets from user input.** If a user pastes a key-like string in
  chat, the UI shows it as their message only; it is not logged and goes only to
  the normal model call.
- **Server binding (v1):** localhost only. FastAPI binds `127.0.0.1` on port
  8000; Vite dev server binds localhost on port 5173. Do not expose to a public
  or shared network in v1 (D-OQ8). Public use needs a new spec with HTTPS, auth,
  and a security review.
- **Dependencies:** add `fastapi` and `uvicorn` to `requirements.txt`; React,
  Vite, and test packages live in `frontend/package.json` with a lockfile. The
  Gemini package name is already correct. No CDN scripts, no remote fonts in v1.
- **Checklist for sign-off (manual, MT19):**
  1. Search page source and browser dev tools responses for the first 8
     characters of the real key: must not appear.
  2. Trigger an error and read the server console: no key, no traceback in the page.
  3. Confirm `.env` is not tracked by git.

---

## 15. Functional Requirements

Style follows `SPEC.md`. Each row is testable and required. The UI runs as a
React.js (Vite) frontend at `http://localhost:5173` with a local FastAPI backend at
`http://localhost:8000`.

| ID | Requirement | Acceptance criteria |
|----|-------------|---------------------|
| UI-FR1 | Web UI entry point | Start the backend with `uvicorn backend.server:app --port 8000` and the frontend with `npm run dev` in `frontend/`. The React page loads at `http://localhost:5173` and shows the heading "Student Helper". With a valid key, the chat input is enabled. |
| UI-FR2 | Empty state | A fresh session shows the welcome text and exactly 4 example chips. The message list is empty. "New chat" is disabled. |
| UI-FR3 | Example prompt chips | Clicking chip 1, 2, or 3 sends its full text as one user message and starts one normal chat turn. Clicking chip 4 turns plan mode on and sends its text to the planner (UI-FR20). Chips are hidden once at least one message exists. |
| UI-FR4 | Send a message | Typing text and pressing Enter, or clicking the built-in send icon, adds one user bubble, clears the input, and starts one turn. Whitespace-only input does not send. |
| UI-FR5 | Assistant reply | When a turn finishes, one assistant bubble shows the plain-text reply and the input is enabled again. One user message gives one visible assistant bubble (no duplicates). An empty reply shows the text from 11 rule 10. |
| UI-FR6 | Loading indicator | While a turn runs, "Assistant is thinking..." shows in the message list and the chat input is disabled. The indicator is removed when the reply, card, or error shows. |
| UI-FR7 | Memory in one session | In one session, after "Hi, I'm Ali. When is the LangChain class?", asking "What's my name?" returns "Ali" (case-insensitive). |
| UI-FR8 | Session isolation | Two browser tabs get different `thread_id`s. A name told in tab A is not known in tab B. |
| UI-FR9 | New chat resets memory | Clicking "New chat" clears visible messages and errors, creates a new `thread_id`, shows the empty state, and turns plan mode off. Asking "What's my name?" after that does not contain the earlier name. |
| UI-FR10 | New chat button state | "New chat" is disabled when the chat is empty and enabled when it has at least one message or error bubble. |
| UI-FR11 | Tool status chips | When the turn calls `course_schedule`, `define_term`, or `study_hours`, the assistant bubble shows the matching friendly chip from 7.5 above the answer. Unknown tool names show "Used a helper tool". Raw tool arguments and outputs are not visible. |
| UI-FR12 | Shared `extract_text` helper | `utils.py` exists and defines `extract_text(content)`. `main.py` and `server.py` both import it. String content returns unchanged. A list of content blocks returns only the `text` of blocks with `type == "text"`, joined in order. Unit tests cover string, block list, mixed blocks, and empty list. The CLI still prints plain text. |
| UI-FR13 | Missing API key | When the required key is not set, the page shows the setup panel with the exact message from `check_api_key()` and the line "Then restart the app." No traceback shows. The chat input is disabled. |
| UI-FR14 | Invalid API key (401/403) | A model error with status 401 or 403, or an invalid-key message, shows the error bubble "The API key looks invalid. Check the key in your .env file and restart the app." with no [Try again] button. No raw error text shows. |
| UI-FR15 | Model not found (404) | A model error with status 404, or a model-not-found message, shows the error bubble "The model name was not found. Check MODEL_NAME in your .env file." with no [Try again] button. No raw error text shows. |
| UI-FR16 | Rate limit (429) | A model error with status 429, or a rate-limit/quota message, shows the error bubble "The AI service is busy right now (rate limit). Wait a few seconds and try again." with a [Try again] button. The user message stays visible. |
| UI-FR17 | Network error | A connection or timeout error shows the error bubble "I cannot reach the AI service. Check your internet connection and try again." with a [Try again] button. No traceback shows. |
| UI-FR18 | Other model error | Any other model error shows "Something went wrong while getting the answer. Try again. If it keeps failing, restart the app." with a [Try again] button. The app stays usable for the next message. |
| UI-FR19 | Try again without duplicates | [Try again] resends the last failed request and adds no second visible user bubble. In chat mode, retry adds no second copy of the user message to the agent's thread memory (tested with a fake agent that saves state before raising). On success, the error bubble is removed and the reply or card shows. The same `thread_id` is used. |
| UI-FR20 | Study plan mode | Clicking "Study plan" shows the active state and changes the input placeholder. Sending calls `build_planner()` with that text only (no chat history), shows the plan card on success, and turns plan mode off. The request and the card stay in the message list. |
| UI-FR21 | Study plan card fields | A valid `StudyPlan` card shows: the title "Study plan", a numbered Topics list, Hours per topic, Total hours, and Tip. Numbers show up to 2 decimals with trailing zeros trimmed (`3`, `1.5`, `7.5`). The card is not raw JSON. |
| UI-FR22 | Study plan failure | If the planner returns no valid `StudyPlan`, the page shows the error bubble "I could not make a plan from that request. Try naming the topics and hours per topic." with no card and no [Try again] button. Plan mode stays on and the chat input stays enabled. |
| UI-FR23 | Plan requests do not change chat memory | A plan request and its result appear in the message list but do not change the chat agent's memory. After a successful plan, asking "What's my name?" still returns the name told earlier in the chat. |
| UI-FR24 | Light and dark theme | With the system in light mode the light palette is used; in dark mode the dark palette is used. Text contrast is at least 4.5:1 and border/focus contrast is at least 3:1 in both modes (checked with a contrast tool). |
| UI-FR25 | Keyboard basics | Every control is reachable with Tab in a logical order and shows a visible focus indicator. Buttons work with Enter and Space. Enter sends from the chat input. |
| UI-FR26 | Focus control | The chat input has focus when the page loads and after "New chat" and after a reply. |
| UI-FR27 | Clear labels and ARIA | The page has one `h1` "Student Helper". Messages show visible "You" and "Assistant" labels. Header and error buttons show visible text ("New chat", "Study plan", "Try again"). Errors start with "[!]". The loading indicator shows its text. The send icon has accessible name and tooltip "Send message", the indicator is a polite status region (`role="status"`, `aria-live="polite"`), and errors use `role="alert"`. |
| UI-FR28 | Mobile layout | At 360 px width there is no horizontal scrolling. All controls are usable by touch. The plan card stacks vertically. The chat input stays at the bottom. |
| UI-FR29 | No disk persistence | Using the UI creates no new chat or session files in the project folder. Page refresh starts an empty chat with a new `thread_id`. |
| UI-FR30 | No key exposure | The real API key value does not appear in page source, visible text, error text, browser dev tools responses, or server log lines emitted by the UI. `.env` stays git-ignored. |
| UI-FR31 | Reduced motion | Under `prefers-reduced-motion: reduce`, the typing animation and smooth scroll stop. The reply still appears. |

---

## 16. Test Plan

### 16.1 Automated tests (no API key needed)
Use fake agents and fake planners with the same call shape as `build_agent()` and
`build_planner()`. The fake chat agent has `invoke(input, config)` and
`get_state(config)`, and records the `thread_id` it gets. Select fakes with
`UI_FAKE=1` or by replacing the agent loader in `server.py` (Section 12).
Backend tests use `pytest` and FastAPI `TestClient`; React tests use `Vitest`
and React Testing Library with a mocked API.

| Test | Covers | What it checks |
|------|--------|----------------|
| `test_extract_text_string` | UI-FR12 | String content returns unchanged. |
| `test_extract_text_blocks` | UI-FR12 | Block list joins only `type == "text"` blocks in order. |
| `test_extract_text_mixed_and_empty` | UI-FR12 | Non-text blocks are ignored; empty list returns `""`. |
| `test_main_uses_shared_extract_text` | UI-FR12 | `main.py` imports `extract_text` from `utils`; CLI output for a block-list reply is plain text. |
| `test_tool_label_map` | UI-FR11 | 3 known tools map to their labels; unknown maps to "Used a helper tool". |
| `test_classify_error_invalid_key` | UI-FR14 | 401, 403, and invalid-key text -> `invalid_key`. |
| `test_classify_error_model_not_found` | UI-FR15 | 404 and model-not-found text -> `model_not_found`. |
| `test_classify_error_rate_limit` | UI-FR16 | 429, "quota", "resource exhausted" -> `rate_limit`. |
| `test_classify_error_network` | UI-FR17 | Connection/timeout exception and keywords -> `network`. |
| `test_classify_error_generic_and_order` | UI-FR18, 14, 15, 16 | Unknown -> `generic`; priority order holds (e.g. 401 with "quota" stays `invalid_key`). |
| `test_format_hours` | UI-FR21 | `3.0` -> `3`, `1.5` -> `1.5`, `7.50` -> `7.5`. |
| `test_thread_id_and_new_chat` | UI-FR7, 8, 9 | React initial id matches `web-<uuid>`; reset makes a new id; the fake agent receives the session id. |
| `test_retry_when_state_saved` | UI-FR19 | Fake agent saves the user message then raises a network error. Retry calls the fake with `None`; fake thread has **one** user message; visible user bubble is one; same `thread_id`; error bubble is gone after success. |
| `test_retry_when_state_not_saved` | UI-FR19 | Fake agent raises before saving. Retry calls the fake with the user message; fake thread has one user message; no duplicate bubble. |
| `test_plan_mode_rules` | UI-FR20, 22, 16 | Success -> plan mode off and card shown. Plan failure -> plan mode stays on, fixed text, no [Try again]. 429 during plan -> plan mode stays on, [Try again] shown, retry calls planner again with the same text. |
| `test_plan_does_not_touch_chat_memory` | UI-FR23 | Fake chat agent memory and fake planner call are separate; planner gets only the plan text; chat memory unchanged. |
| `test_missing_key_panel` (with key env deleted) | UI-FR13 | Setup panel shows the `check_api_key()` message and restart line; chat is not started. |
| `test_no_key_in_logs` | UI-FR30 | Scrubber replaces key values in log text before logging. |
| `test_ui_flow_fake_agent` (React Testing Library) | UI-FR2, 3, 4, 5, 6, 9, 10, 11, 17, 19, 21 | Empty state has 4 chips; chip click sends; send adds one user bubble and reply; fake tool call shows chip; network error and retry; New chat enables/disables and clears; plan card fields show. |
| `test_fake_mode_banner` | 7.10 | With `UI_FAKE=1` the banner "Test mode: fake agent" shows; without it, it does not. |
| Existing `test_tools.py`, `test_config.py` | Regression | Still pass unchanged. |

### 16.2 Manual test cases (need a running app)
Each test is independent. Set up its own preconditions before you start.
Use a terminal with the project venv active, the backend running with
`uvicorn backend.server:app --port 8000`, and the frontend running with `npm run dev` in
`frontend/`. Unless a case says otherwise, the app is open at
`http://localhost:5173` with an empty chat.

| ID | Preconditions | Steps | Expected result |
|----|---------------|-------|-----------------|
| MT1 | Valid key in `.env` for the selected model; app freshly started; empty chat. | Open the page. Check the header, body, and input. | Heading "Student Helper" shows; welcome text and 4 chips show; chat input is enabled; "New chat" is disabled; "Study plan" shows and is off. |
| MT2 | Valid key; app freshly started; empty chat. | Type "When is the Python class?" and press Enter. Wait for the reply. | One user bubble; while waiting, chat input is disabled and "Assistant is thinking..." shows; then one assistant bubble with "Mon & Wed, 7-9 PM" and the chip "Checked class schedule"; input is cleared and enabled. |
| MT3 | Valid key; app freshly started; empty chat. | Send "Hi, I'm Ali. When is the LangChain class?" and wait. Then send "What's my name?" and wait. | First reply contains "Sat, 3-6 PM"; second reply contains "Ali" (any case). |
| MT4 | Valid key; app freshly started; empty chat. | Send "Hi, I'm Ali. When is the LangChain class?" and wait. Click "New chat". Check the screen. Send "What's my name?" and wait. | After click: messages are cleared, empty state with 4 chips shows, "New chat" is disabled. The answer does not contain "Ali". |
| MT5 | Valid key; app freshly started. Tab A: open the app, send "Hi, I'm Ali. When is the LangChain class?" and wait for the reply. Tab B: open the app URL; its chat is empty. | In tab B, send "What's my name?" and wait. | The tab B answer does not contain "Ali". |
| MT6 | Valid key; app freshly started; empty chat. | Click the chip "What is a tool?" and wait. | The chip text appears as one user bubble; the chips are hidden; the reply contains "a function the model can call" and the chip "Looked up a term". |
| MT7 | Valid key; app freshly started; empty chat. | Send "I have 5 topics, 1.5 hours each. How much time do I need?" and wait. | The reply contains "7.5" and the chip "Calculated study hours". |
| MT8 | Valid key; app freshly started; empty chat. | Click "Study plan". Check the toggle and placeholder. Send "Plan LangChain basics, 1 hour per topic" and wait. | Toggle shows active and placeholder reads as in 7.9. Then the card shows title "Study plan", numbered Topics, Hours per topic, Total hours, and Tip in plain numbers; no raw JSON; plan mode is off; input is enabled. |
| MT9 | Valid key; app freshly started; empty chat. | Send "Hi, I'm Ali. When is the LangChain class?" and wait. Click "Study plan", send "Plan LangChain basics, 1 hour per topic", wait for the card. Then send "What's my name?" and wait. | The card shows and plan mode turns off; the plan request and card stay in the list. The last answer contains "Ali". |
| MT10 | `.env` has no key for the selected model (for Gemini: `GOOGLE_API_KEY` unset); app freshly started. | Open the page. | Setup panel shows the exact `check_api_key()` message and "Then restart the app." No traceback. Chat input is disabled. |
| MT11 | `.env` has a wrong key for the selected provider; app freshly started. | Send "When is the Python class?" and wait. | The user bubble stays; an error bubble shows "The API key looks invalid. Check the key in your .env file and restart the app."; no [Try again] button; no traceback or key in the page. |
| MT12 | Valid key in `.env`; `MODEL_NAME` set to a model that does not exist (for example `google_genai:no-such-model`); app freshly started. | Send "When is the Python class?" and wait. | An error bubble shows "The model name was not found. Check MODEL_NAME in your .env file."; no [Try again] button; no traceback. |
| MT13 | Valid key; app freshly started; empty chat; network on. | Send "Hi, I am Ali. When is the Python class?" and wait for the reply. Turn off the network (or block the provider). Send "What is a tool?" and wait. Turn the network back on. Click [Try again] and wait. Send "What's my name?" and wait. | After network off: error bubble "I cannot reach the AI service. Check your internet connection and try again." with [Try again]; the user bubble "What is a tool?" shows once. After reconnect and [Try again]: the error bubble is replaced by one reply with chip "Looked up a term"; the user bubble still shows once; input is enabled. The last answer contains "Ali". |
| MT14 | Valid key; a chat with at least one user message, one assistant message with a tool chip, and one plan card. | Set the system/browser to light mode and inspect the screen. Switch to dark mode and inspect again. Check each text/background pair with a contrast tool. | Light palette in light mode; dark palette in dark mode. Text contrast is at least 4.5:1; border and focus contrast is at least 3:1 in both modes. |
| MT15 | Valid key; app freshly started; empty chat. | Use Tab only to reach the 4 chips, "Study plan", "New chat", the chat input, and the send icon. Activate a chip with Enter (or Space). Type a question and press Enter. | Every control gets a visible focus ring in a logical order; the chip sends; buttons work with Enter/Space; Enter sends the typed question. |
| MT16 | Valid key; a chat that shows a plan card (complete MT8 steps first in this same session). | Set the browser width to 360 px (or use a phone). | No horizontal scroll; header, bubbles, plan card, and input fit; plan card stacks vertically; chat input stays at the bottom. |
| MT17 | Valid key; a chat with at least one message. | Refresh the page. Check the messages. Check the project folder for new files. | Empty chat with welcome text and 4 chips; "New chat" is disabled; no new chat or session files in the project folder. |
| MT18 | Valid key; app freshly started; empty chat. | Send "Explain agents in 10 short points." and wait. | Text wraps inside the bubble; the page does not scroll sideways; the full reply shows with no silent cut. |
| MT19 | Valid key in `.env`; app running. Note the first 8 characters of the key. | Search page source and browser dev tools responses (Network/WebSocket) for the key prefix. Trigger one error (for example turn off the network and send). Read the server console output. Check `git check-ignore .env` (or `git status`). | The key prefix does not appear in page source, visible text, responses, error text, or console lines from the UI. No traceback in the page. `.env` is git-ignored. |
| MT20 | No key needed. Start the backend with `UI_FAKE=1` in the environment. | Open the page and send "When is the Python class?". | Banner "Test mode: fake agent" shows at the top; the reply comes from the fake agent; no model call is made. |
| MT21 | Valid key; OS "reduce motion" is on. | Send a message and watch the typing indicator and scroll. | No pulsing animation or smooth scroll; the reply still appears. |

### 16.3 Not covered by manual tests
- Rate limit (429), generic model error, and plan failure need forced faults.
  They are covered by the automated classifier, plan-mode, backend API, and
  React tests with fake agents. A real 429 can be checked live if it happens.
- Retry memory duplication is checked by the automated retry tests (a manual
  test cannot see the checkpointer state directly). MT13 checks the visible retry flow.

### 16.4 Live smoke test (optional, needs key)
One end-to-end pass: MT2, MT3, MT8 (tool chip, memory, plan card).

---

## 17. Implementation Plan

Five small milestones. Each is testable on its own. Do not start the next
milestone until the current one passes its "Done when" checks. The CLI must keep
working at every milestone.

### 17.1 Milestones

| Milestone | Scope | Done when |
|-----------|-------|-----------|
| **M1 — Helpers + chat shell with fake agent** | Create `utils.py` with `extract_text`; change `main.py` to import and use it. Replace `streamlit` with `fastapi` and `uvicorn` in `requirements.txt` (F2 package name is already fixed). Create `ui_helpers.py` (`tool_label`, `classify_error`, `format_hours`). Create `server.py` FastAPI backend with chat/plan endpoints and a `UI_FAKE=1` fake agent/planner. Create React.js app in `frontend/` (Vite): header, empty state with 4 chips, message list, React chat input with icon send button, palette light/dark via `prefers-color-scheme`, basic labels and keyboard. Write `tests/test_utils.py`, `tests/test_ui.py` (backend and helper tests with fakes), and React component tests. | No-key tests pass (`pytest tests/test_utils.py tests/test_ui.py tests/test_tools.py tests/test_config.py` and `npm test` in `frontend/`). Backend (`uvicorn backend.server:app --port 8000`) and frontend (`npm run dev` in `frontend/`) start with the fake agent; MT1 and MT20 pass. `python -m backend.main` still works as before (shared `extract_text`). |
| **M2 — Real agent + memory + New chat** | Connect the cached `build_agent()` in `server.py`; `thread_id` in React state sent with each chat request; loading indicator; tool chips; reply text through `extract_text`; "New chat" reset and button state; add the prompt line "Reply in plain text only." to `agent.py` (17.2). | MT2–MT7 pass. Automated memory, new-chat, and tool-chip tests pass with the fake agent. `python -m backend.main` still shows the same CLI behavior. |
| **M3 — Errors + Try again** | Setup panel for missing key; wire `classify_error` for 401/403, 404, 429, network, and generic; fixed error bubbles; [Try again] only for retryable cases; state-aware retry (8.5, Option A); plan-mode error reuse; key-scrubbed logging. API returns only error classes and fixed messages. Add classifier and retry tests (backend and React). | MT10–MT13 and MT19 pass. Classifier and retry tests pass (no duplicate in fake thread memory). Verify `invoke(None, config)` resume on the installed LangGraph version; if it fails, apply Option B fallback (8.5) and record it. |
| **M4 — Study plan mode** | "Study plan" toggle and active state; placeholder change; chip 4 wiring; cached or per-call `build_planner()` in `server.py`; plan card (7.6); plan failure bubble; plan mode rules (D13); plan retry. Add plan tests (backend and React). | MT8 and MT9 pass. Plan mode rules tests pass (success -> off; failure -> stays on; 429 -> stays on with [Try again]). Plan card tests pass. |
| **M5 — Docs + final test pass** | Update `README.md` (web UI run steps, `GOOGLE_API_KEY`/OpenAI note, `UI_FAKE=1` test mode, test commands). Update `SPEC.md` tech stack (F3). Update `.env.example` (F4: add `GOOGLE_API_KEY` and Gemini `MODEL_NAME` example). Final pass of all automated tests and manual MTs. Security checklist (Section 14). | All UI-FRs checked. README steps run as written. `python -m backend.main` works unchanged. All no-key tests pass. Manual test results recorded. |

### 17.2 Exact system prompt change (M2)
Current `SYSTEM_PROMPT` in `agent.py` has 3 lines. Add one line at the end:

```python
SYSTEM_PROMPT = """You are a friendly Agentic AI teacher.
Use the tools for timings, definitions and study hours.
Keep answers short and simple for beginners.
Reply in plain text only."""
```

No other prompt change in v1.

### 17.3 File layout after approval
```
student-helper/
  backend/                     # NEW: Python backend package
    __init__.py                # NEW: backend package marker
    utils.py                   # NEW: extract_text(content), shared by main.py and server.py
    ui_helpers.py              # NEW: tool_label, classify_error, format_hours
    server.py                  # NEW: FastAPI backend (chat/plan endpoints, cached agent, fakes)
    agent.py                   # SMALL EDIT: add one prompt line (17.2)
    config.py                  # existing: settings + API key check
    tools.py                   # existing: 3 tools
    planner.py                 # existing: StudyPlan + build_planner()
    main.py                    # SMALL EDIT: import and use extract_text (same CLI behavior)
  frontend/                    # NEW: React.js + Vite app
    package.json               # NEW: React, Vite, Vitest, Testing Library scripts/deps
    vite.config.js             # NEW: dev server + proxy to FastAPI
    index.html                 # NEW: React page shell
    src/main.jsx               # NEW: React entry
    src/App.jsx                # NEW: chat UI, state, API calls
    src/styles.css             # NEW: palette tokens, bubbles, chips, responsive rules
    src/App.test.jsx           # NEW: React Testing Library flow tests
  tests/test_utils.py          # NEW: extract_text tests + shared use in main.py
  tests/test_ui.py             # NEW: backend/helper tests, retry, plan, fake API flow tests
  requirements.txt             # EDIT: add fastapi, uvicorn; remove streamlit
  SPEC.md                      # EDIT: fix tech stack names (F3)
  .env.example                 # EDIT: add GOOGLE_API_KEY and Gemini example (F4)
  README.md                    # EDIT: add web UI section and test commands
```

---

## 18. Open Questions and Assumptions

### Open Questions
**None.** All 12 questions from the first draft are answered in Section 4.1.
Findings F1–F4 in Section 1.2 have an agreed fix path in the milestones. If you
want a different fix, say so before "APPROVED".

### Assumptions (confirm or correct)
- A1: The UI runs on the same machine as the Python project; one student per
  browser tab; modern Chrome, Edge, Firefox, or Safari.
- A2: `build_agent()` and `build_planner()` stay as they are, except the one
  system prompt line in 17.2. `StudyPlan` keeps its 4 fields (`topics`,
  `hours_per_topic`, `total_hours`, `tip`).
- A3: The CLI (`main.py`) keeps the same usage and printed output. The only
  planned edit is using the shared `extract_text` (same printed text for plain
  string replies).
- A4: React component state is enough; no accounts or login.
- A5: Node.js with npm is installed. React + Vite provide the frontend build and
  dev server, and Node's `crypto.randomUUID()` is available in the browser.
- A6: Tool labels in 7.5 are the v1 wording; they can change without changing
  behavior.
- A7: The example prompts use the sample data in `tools.py` (`python`,
  `langchain`, `agent`, `tool`).
- A8: The owner runs the app locally with a valid Gemini key (`GOOGLE_API_KEY`)
  or, optionally, an OpenAI key (`OPENAI_API_KEY`).

---

## 19. Risks

| ID | Risk | Likelihood | Impact | Mitigation |
|----|------|------------|--------|------------|
| R1 | Free-tier rate limits (429, quota) block a demo | Medium | High | Fixed 429 bubble + [Try again]; key-free test suite; demo with few requests. |
| R2 | Model returns content as block lists instead of a string | Medium | High | Shared `extract_text` in `utils.py` with unit tests; used by both CLI and UI. |
| R3 | Long replies fill the screen or cost many tokens | Medium | Medium | Existing "short and simple" prompt plus "Reply in plain text only."; wrap text in bubbles; no silent cut. |
| R4 | Double click or retry duplicates messages or sends twice | Medium | High | Busy flag disables input/send while a call runs; user message appended once; React state guarded; React Testing Library flow tests. |
| R5 | `InMemorySaver` grows with every new chat in a long-running server | Low (v1) | Medium | Local use only; restart clears memory; accepted by D-OQ6. |
| R6 | Server restart loses in-memory chat while a page is open | Low | Low | Accepted; refresh starts a new session; no error needed. |
| R7 | Tool calls are not shown because the provider/graph returns them differently | Medium | Medium | Read tool calls from this turn's messages in one helper; unknown names show "Used a helper tool"; test with fake agent and live smoke. |
| R8 | `invoke(None, config)` does not resume reliably in the installed LangGraph version | Medium | Medium | Test early in M3; fallback Option B (fresh thread on retry, loses earlier memory for that chat) and record it. |
| R9 | New error messages miss some provider wording (for example Gemini "API_KEY_INVALID") | Medium | Low | Classifier matches status codes first plus common phrases; generic fallback; unit tests with real provider phrases. |
| R10 | Error text or logs leak the API key or internal paths | Low | High | Fixed error message table; scrub keys before logging; security checklist (MT19). |
| R11 | `requirements.txt`, `SPEC.md`, and `.env.example` stay out of sync with the primary Gemini provider | Medium | Medium | `requirements.txt` package name is already fixed (F2). Verify `pip install -r requirements.txt` in M1. Fix `SPEC.md` and `.env.example` in M5 (F3, F4). |
| R12 | `UI_FAKE=1` is left on when starting the backend during a real demo | Low | Medium | Visible banner "Test mode: fake agent"; default off; documented in README. |
| R13 | React accessibility gaps (focus, ARIA roles, reduced motion) | Medium | Low | Required in v1 (10.2); automated checks and manual MT15/MT21. |
| R14 | Dark mode contrast failures after custom CSS | Medium | Medium | Use palette tokens only; contrast check (MT14) in both modes before sign-off. |
| R15 | React/Vite or FastAPI version differences (API changes) | Low | Medium | Pin minimum versions in M1 and commit `package-lock.json`; use stable React function components and FastAPI routes. |
| R16 | Planner often fails to return a structured plan for unclear requests | Medium | Medium | Fixed plan failure text; plan mode stays on; user edits and sends again. |
| R17 | Editing `main.py` for `extract_text` changes CLI output | Low | Medium | Unit test for `main.py` import; manual CLI run in M1 and M5; keep the print format the same. |

---

## 20. Change Log

### v3 — UI stack changed to React.js
- Replaced the Streamlit UI stack with a React.js frontend (Vite) and a Python 3
  FastAPI backend (`server.py`). Updated D-OQ2, Section 12, file layout, tests
  (pytest + Vitest/React Testing Library), run commands, ports (5173/8000),
  session handling (`crypto.randomUUID()` in React state), and assumptions.
- Removed Streamlit-specific framework limits: focus control, ARIA roles, and
  reduced motion are now required in v1 (10.2, UI-FR26, UI-FR27, UI-FR31).
- Theme now follows system preference via CSS `prefers-color-scheme`; the
  Streamlit settings-menu mention is removed (D9, 9.4).
- Updated the custom React input/icon send button and accessible name text
  (7.3, 11). UI/UX layout and flow stay the same; only framework-specific
  accessibility limits are removed.

### v2 — revision after review answers
- Added Section 4 "Decisions": recorded answers D-OQ1 to D-OQ12 and design choices
  D1 to D13. Removed the answered items from Open Questions (now none).
- Added Section 1.1 "Current state" and 1.2 "Findings": `utils.py` is missing,
  `main.py` does not import `extract_text` yet, wrong Gemini package name was in
  `requirements.txt` (the owner fixed it to `langchain-google-genai` during this
  revision), mismatched package names in `SPEC.md`, missing Gemini key example
  in `.env.example`. Remaining fixes placed in M1 and M5. No source files edited
  by me.
- `extract_text` now lives in `utils.py` (shared by `main.py` and `app.py`), not in
  `ui_helpers.py` (D-OQ1).
- Fixed the plan-mode contradiction: plan mode turns OFF after a successful plan
  and stays ON after any error (7.9, 8.3, 8.4, UI-FR20, UI-FR22, D13).
- Removed streaming from v1: deleted former milestone M5; D7 is now full reply
  only; streaming moved to "Later" (3, 8.2). Updated related text in 7.4.
- Accepted Streamlit's icon send button; removed the separate "Send" text button
  from 6.1, 6.3, 6.4, 7.3, 11, and UI-FR4. Accessible name or tooltip where the
  framework allows (UI-FR27).
- Marked focus control, ARIA details, and reduced motion as "best effort"
  (UI-FR26, UI-FR27, UI-FR31). Added Section 10.3 "Known framework limits".
- Simplified accessibility: kept keyboard, contrast, and clear labels in v1;
  moved NVDA/Narrator testing and full WCAG 2.1 AA claims to "Later" (10.4).
- Added error cases: invalid API key (401/403) and model not found (404) to the
  error table (8.4), classifier priority table, tests, and UI-FR14/UI-FR15.
  Added the rule that [Try again] shows only for 429, network, and generic errors
  (D12), and a new error bubble text for generic errors.
- Added 8.5 "Try again and saved memory": two options with pros/cons and the
  recommendation (Option A: inspect state, resume with `invoke(None, config)` if
  the failed message was saved; fallback Option B). Added retry tests (UI-FR19).
- Made every manual test independent with its own preconditions (Section 16.2);
  fixed the former MT9 to send its own setup message (now MT9).
- Reduced milestones to 5: M1 helpers + chat shell with fake agent, M2 real agent
  + memory + New chat, M3 errors + Try again, M4 study plan mode, M5 docs + final
  test pass. Moved visual design, basic labels, and keyboard basics into M1.
- Renumbered requirements to `UI-FR1` to `UI-FR31` (removed full-ARIA and
  streaming-era wording; added shared helper, two new error cases, and retry
  idempotency).
- Added the exact system prompt change in 17.2: add the line
  "Reply in plain text only." (OQ11/D-OQ11).
- Added 7.10 "Test-mode banner" for `UI_FAKE=1`, with test MT20 and risk R12.
- Kept the rule that the CLI (`main.py`) works unchanged (A3, M1, M5, R17).
- Added this Change Log.

### v1 — first draft
- Initial spec with 18 sections, 28 requirements, 7 milestones, 12 open questions,
  streaming as a later milestone, 3 options for the UI layer (Streamlit recommended).
