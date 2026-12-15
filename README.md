# Simran AI – Personal Desktop Voice Assistant

Simran AI is a local-first Linux desktop assistant project. The repository currently includes a PySide6 desktop UI and a FastAPI backend with local AI chat integration (Ollama by default) and an optional OpenAI cloud integration.

> **Status note:** Phase 3 backend/AI integration is implemented in code. Local Ollama integration is the default path (`llama3.2:3b`). OpenAI integration is preserved as an optional provider (requires a real configured API key for live verification). Automated tests use mocked providers and do not require a real OpenAI key.

## What is implemented (verified)

### Phase 1 – Foundation
- Typed configuration with environment/.env loading (`app/config.py`)
- Logging (`app/core/logging.py`)
- SQLite + SQLAlchemy database foundation (`app/db/`)
- Models: `AppSetting`, `ChatMessage`
- Automated tests for config/logging/database

### Phase 2 – Desktop Application
- PySide6 desktop app (`python -m app.main` / `python -m desktop.main`)
- Frameless main window with minimize/maximize/close controls
- Dashboard, sidebar navigation, and pages:
  - Home / Dashboard
  - Chat
  - Voice Assistant (UI placeholder only)
  - Tasks & Reminders (placeholder)
  - Notes (placeholder / local scratch pad not persisted)
  - Settings
  - About Simran
- Chat UI with message bubbles, timestamps, enter-to-send, clear conversation, voice button (UI only)
- Settings persistence (theme/language/start page/timestamps) in local SQLite
- Desktop tests (offscreen)

### Phase 3 – Backend & AI Integration (code implemented; local Ollama default)
- FastAPI app with lifespan DB initialization (`app/api/main.py`)
- Local CORS configuration for localhost desktop use
- Structured API error responses (validation/AI/unhandled)
- Health endpoint
- Versioned chat/settings API endpoints
- AI service (`app/services/ai_service.py`) with provider selection
  - **Ollama (default, local):** uses Ollama's local `/api/chat` endpoint (`OLLAMA_BASE_URL`, `OLLAMA_MODEL`)
  - **OpenAI (optional, cloud):** preserved integration using official `openai` Python SDK (`AsyncOpenAI`, `OPENAI_API_KEY`)
  - Configurable timeout/context limit
  - Handles missing config, auth errors, rate limits, timeouts, connection errors, model-not-found, and empty responses
  - No fake AI responses on failure
- Chat orchestration (`app/services/chat_service.py`)
  - Stores user messages locally
  - Builds bounded conversation context (`MAX_CONVERSATION_MESSAGES`)
  - Calls AI service and stores assistant response on success
  - Does not store fake assistant messages on AI failure
- Desktop chat panel updated to support backend integration
  - Uses HTTP backend client (`desktop/api_client.py`) by default
  - Shows loading/sending state
  - Displays real assistant responses when backend returns them
  - Shows honest connection/configuration errors when unavailable
  - Preserves local ChatService compatibility for tests/local mode
- API/AI/desktop-backend tests with mocked provider responses

## Not implemented / not verified yet
- Real OpenAI end-to-end verification with a configured API key (OpenAI provider path is preserved but not live-verified in this environment)
- Speech-to-text / text-to-speech / wake word
- Desktop automation tools
- Tasks/reminders engine
- Persistent notes
- Permission/confirmation system for sensitive actions
- Streaming AI responses

## Project structure

```text
app/
  api/
    main.py            # FastAPI app + lifespan + error handlers
    deps.py            # API dependencies
    schemas.py         # Pydantic request/response schemas
    routes/
      health.py
      chat.py
      settings.py
  core/                # logging
  db/                  # SQLAlchemy base/session/init/models
  services/
    ai_service.py      # OpenAI integration
    chat_service.py    # chat persistence + AI orchestration
    settings_service.py
  config.py
  main.py              # desktop launcher
desktop/
  api_client.py        # HTTP client for local FastAPI backend
  components/          # title bar, sidebar, chat panel/bubbles
  pages/               # UI pages
  styles/              # theme/QSS
  window.py
  app.py
tests/
```

## Setup

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

For development/tests:

```bash
pip install -r requirements-dev.txt
```

## Environment configuration

Copy `.env.example` to `.env` and set values as needed:

```bash
cp .env.example .env
```

Important variables:

```env
# AI provider: "ollama" (local default) or "openai"
AI_PROVIDER=ollama

# Ollama (local)
OLLAMA_BASE_URL=http://127.0.0.1:11434
OLLAMA_MODEL=llama3.2:3b

# OpenAI (optional cloud provider)
OPENAI_API_KEY=            # set in .env only (never commit)
OPENAI_MODEL=gpt-4o-mini

# Shared AI settings
AI_REQUEST_TIMEOUT=30
MAX_CONVERSATION_MESSAGES=20

# API / storage
API_HOST=127.0.0.1
API_PORT=8000
API_ENABLED=false
DATABASE_URL=sqlite:///data/simran.db
```

Security notes:
- Never commit `.env` or real API keys.
- The UI/API settings responses do not expose the OpenAI API key.

## Run the FastAPI backend (Phase 3)

Make sure Ollama is running and the configured model is available (default: `llama3.2:3b`):

```bash
ollama list
curl http://127.0.0.1:11434/api/tags
```

Start the API:

```bash
source .venv/bin/activate
uvicorn app.api.main:app --host 127.0.0.1 --port 8000
```

Health check:

```bash
curl http://127.0.0.1:8000/health
```

## Run the desktop app

```bash
source .venv/bin/activate
python -m app.main
```

Alternative:

```bash
python -m desktop.main
```

Desktop/backend behavior:
- The desktop chat UI attempts to use the local FastAPI backend.
- If the backend is not running, the UI shows an honest connection error.
- With the default Ollama provider, the backend returns a real local-model reply when Ollama is reachable.
- If the OpenAI provider is selected but `OPENAI_API_KEY` is missing, the API returns a configuration error and the UI shows it.

## API endpoints (implemented)

- `GET /health`
- `GET /api/v1/chat/history`
- `POST /api/v1/chat`
- `DELETE /api/v1/chat/history`
- `GET /api/v1/settings`
- `PUT /api/v1/settings`

## Tests

```bash
source .venv/bin/activate
QT_QPA_PLATFORM=offscreen pytest -q
```

Notes:
- AI provider calls are mocked in tests.
- No real OpenAI API key is required for the automated test suite.
- Local Ollama integration can be verified separately when Ollama is running.

## Security and reliability measures

- Environment-only secret loading for provider credentials (OpenAI API key)
- No API key exposure in UI/settings API responses
- Input validation for chat messages (Pydantic + service checks)
- Bounded conversation context (`MAX_CONVERSATION_MESSAGES`)
- Structured error handling for AI/auth/rate-limit/timeout/connection/model-not-found failures
- No fake assistant responses when AI fails
- Desktop network operations run in background worker threads
- Localhost-only CORS origins for local desktop use
- No arbitrary command execution from AI output

## Roadmap

- [x] Phase 1: Foundation
- [x] Phase 2: Desktop UI foundation
- [ ] Phase 3: Backend & AI agent integration (code implemented; real OpenAI E2E verification pending)
- [ ] Phase 4: Voice input/output + wake word
- [ ] Phase 5: Desktop automation/tools with confirmations
- [ ] Phase 6: Tasks/notes/productivity integrations
- [ ] Phase 7: Packaging and hardening

## License

TBD.
