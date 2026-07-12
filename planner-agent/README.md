# TripMind planner agent

Terminal LangGraph agent for trip planning (preferences → search → itinerary). Run everything from this directory (`planner-agent/`).

## Prerequisites

- **Python 3.12** recommended (`python3.12`). Avoid using bare **Python 3.14** from Homebrew for this project unless you manage your own venv there—system `python3` often has no project packages installed.
- An [OpenAI API key](https://platform.openai.com/api-keys) for the chat model.
- Optional: `GOOGLE_MAPS_API_KEY` for live hotel/activity search (otherwise mock data is used).

## Setup

Create and activate a virtual environment, then install dependencies:

```bash
cd planner-agent
python3.12 -m venv .venv
source .venv/bin/activate   # Fish: source .venv/bin/activate.fish
pip install -r requirements.txt
```

Copy or create `.env` in `planner-agent/`:

```env
OPENAI_API_KEY=sk-...
# optional
GOOGLE_MAPS_API_KEY=...
```

## Run the terminal app

Always use the venv Python (not system `python3`):

```bash
cd planner-agent
source .venv/bin/activate   # Fish: source .venv/bin/activate.fish
python main.py
```

Without activating the venv:

```bash
cd planner-agent
.venv/bin/python main.py
```

Fish:

```fish
cd planner-agent
source .venv/bin/activate.fish
python main.py
```

You should see `TripMind — AI Trip Planner` and a `You:` prompt. Use **Ctrl+C** to exit.

The terminal **streams itinerary tokens** as they are generated (long replies appear progressively). Preference and feedback turns still arrive as a single message (structured LLM output).

## HTTP API

The FastAPI server lives in `api/app.py` (REST + SSE). It uses the same agent, venv, and `.env` as the terminal app — complete **Setup** above first (`pip install -r requirements.txt` installs `fastapi` and `uvicorn`).

### Start the API server

From `planner-agent/` with the venv activated:

```bash
cd planner-agent
source .venv/bin/activate   # Fish: source .venv/bin/activate.fish
uvicorn api.app:app --reload --port 8000
```

Fish (activate script is different from bash/zsh):

```fish
cd planner-agent
source .venv/bin/activate.fish
uvicorn api.app:app --reload --port 8000
```

Without activating the venv:

```bash
cd planner-agent
.venv/bin/uvicorn api.app:app --reload --port 8000
```

You should see Uvicorn listening on `http://127.0.0.1:8000`. Use **Ctrl+C** to stop.

### Verify it is running

```bash
curl -s http://127.0.0.1:8000/health
# {"status":"ok"}
```

Interactive API docs (Swagger UI): **http://127.0.0.1:8000/docs**

### Starting a conversation (`thread_id`)

There is no separate “create thread” endpoint. **Your client picks a `thread_id`** (any stable string; a UUID is fine) and sends it in the URL. The first message POST starts the conversation; LangGraph creates checkpoint state automatically.

```bash
# Example: generate once per trip/session in your app
THREAD_ID="7f3c9a2e-4b1d-4e8a-9c0d-1a2b3c4d5e6f"

curl -s -X POST "http://127.0.0.1:8000/v1/trips/${THREAD_ID}/messages" \
  -H "Content-Type: application/json" \
  -d '{"text": "Trip from NYC to Lisbon in July"}'
```

Reuse the same `thread_id` on every follow-up message so the agent remembers preferences and the itinerary. Interactive UIs should prefer the streaming endpoint below for quick-reply chips.

### Endpoints

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/health` | Liveness check |
| `GET` | `/docs` | Swagger UI |
| `POST` | `/v1/trips/{thread_id}/messages` | One blocking turn |
| `POST` | `/v1/trips/{thread_id}/messages/stream` | One streaming turn (SSE) |

### Blocking turn

```bash
curl -s -X POST "http://127.0.0.1:8000/v1/trips/my-session/messages" \
  -H "Content-Type: application/json" \
  -d '{"text": "Trip to Santorini next month", "format": "html"}'
```

The response includes `assistant_text` rendered in the requested `format`, plus
`format` and `content_type`. `trip_structured_data` always stays canonical (the
itinerary body is Markdown). `suggested_replies` is always `null` here — use the
streaming endpoint below for quick-reply chips.

### Streaming turn (SSE)

```bash
curl -N -X POST "http://127.0.0.1:8000/v1/trips/my-session/messages/stream" \
  -H "Content-Type: application/json" \
  -d '{"text": "Trip to Santorini next month", "format": "markdown"}'
```

Event types (Server-Sent Events):

| Event | When |
|-------|------|
| `token` | Streamed text chunk (itinerary, questions, summaries, extras) |
| `assistant_message` | Full short reply (fallback when streaming is unavailable) |
| `structured` | `trip_structured_data` JSON payload |
| `suggested_replies` | Tappable quick-reply chips (`replies`: list of strings) |
| `error` | User-safe error (`message`, `code`) |
| `turn_end` | Turn finished (`current_node`, `format`) |

During preference collection, `trip_structured_data.attributes.pending_preference_key`
may indicate which field is being asked for (e.g. `destination`, `vibe`).

Use the same `thread_id` in the URL to keep LangGraph checkpoint state across requests.

### Output formatting

The agent always produces canonical **Markdown**; display formatting is decoupled and chosen by the consumer.

- Per request: send `"format": "plain" | "markdown" | "html"`.
- Server default: `TRIPMIND_OUTPUT_FORMAT` (defaults to `markdown`).
- Terminal default: `TRIPMIND_CONSOLE_FORMAT` (defaults to `markdown`).

Streaming behavior by format:

- `markdown` — `token` events stream live (token-by-token); the client renders Markdown.
- `plain` / `html` — token text is buffered and delivered as a single formatted `assistant_message` per segment (Markdown can't be converted token-by-token), with a `format` field on the event. `turn_end` always carries the active `format`.

## Logging and errors

TripMind logs to **`logs/tripmind.log`** (rotating, gitignored) and prints only **short user messages** to the terminal. Full LLM message payloads, HTTP details, and stack traces go to the log file.

Optional environment variables:

```env
LOG_LEVEL=INFO              # file log level (DEBUG for more detail)
LOG_CONSOLE_LEVEL=CRITICAL  # terminal: no tripmind logs (chat only); set WARNING to debug
LOG_DIR=logs
LOG_FILE=tripmind.log
```

On provider failures (quota, auth, rate limits), the session **stays open**—fix billing or `.env` and try another message.

| Error | Fix |
|-------|-----|
| Quota / billing message in the terminal | Check [OpenAI billing](https://platform.openai.com/settings/organization/billing); see `logs/tripmind.log` for `provider_quota`. |
| `ModuleNotFoundError: No module named 'dotenv'` (or `langchain`, etc.) | Dependencies are not installed in the interpreter you used. Activate `.venv` or run `.venv/bin/python main.py`. |
| `can't open file '.../trip-planner/main.py'` | `main.py` lives under `planner-agent/`, not the repo root. `cd planner-agent` first. |
| `OPENAI_API_KEY is not configured` (HTTP 503) | Add a real key to `planner-agent/.env` and restart Uvicorn. |
| `'case' builtin not inside of switch block` when activating venv | You are in Fish; use `source .venv/bin/activate.fish`, not `activate`. |

To skip bytecode caches locally (optional):

```bash
export PYTHONDONTWRITEBYTECODE=1
```

`__pycache__/` folders are normal Python cache directories and are gitignored.

## Layout (high level)

- `main.py` — terminal entrypoint (streaming)
- `api/app.py` — FastAPI REST + SSE
- `agent/runner.py` — shared invoke/stream turn runner
- `agent/` — LangGraph graph, nodes, state
- `features/` — lodging, flights, activities (schema, tools, builders per vertical)
- `schemas/` — shared structured trip payload (`TripStructuredDataV1`)
- `integrations/` — Google Places client
- `core/` — logging, errors, LLM gateway, stream events/sink
- `logs/` — runtime log file (created on first run, gitignored)
