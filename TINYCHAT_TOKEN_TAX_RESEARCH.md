# TinyChat / Simran AI — Token Tax Research Report

**Date:** 2026-12-15
**Repository:** `/home/jagarapu/Simran-AI-Agent` (git repo, branch `main`, HEAD `0eea6e8`)
**Scope:** Technical investigation only (no code changes, no installs, no commits).
**Note on naming:** The user request refers to “TinyChat”, but the repository, package, and UI identify the project as **Simran AI** (`pyproject.toml` name `simran-ai`, `README.md` title “Simran AI – Personal Desktop Voice Assistant”, `app/config.py` default `app_name="Simran AI"`). This report treats this repository as the target project and calls out the naming mismatch as a verification item.

---

## 1. Executive summary

This repository is a local-first Linux desktop assistant prototype (PySide6) with a FastAPI backend that forwards chat messages to OpenAI’s chat completions API. The codebase **does not implement any token-counting, token-budgeting, tokenizer selection, prompt compression, caching, or multilingual token-optimization logic**. It also **does not measure or log OpenAI token usage**.

For non-English languages (including Telugu script and Romanized Telugu), the system simply passes the raw user/assistant UTF-8 text through to OpenAI as chat messages and stores it as SQLite text. The only relevant limits are:
- a **character** limit on API input (`max_length=4000`, Pydantic) and
- a **message-count** conversation context window (`MAX_CONVERSATION_MESSAGES`, default 20).

These are not token-aware and do not address the “Token Tax” (the tendency for non-English text, especially Indic scripts, to consume more tokens than equivalent English text under common BPE tokenizers).

**Conclusion (evidence-based):** There is no verified implementation in this codebase that addresses Token Tax for Telugu or other non-English languages. The repo contains only a UI language preference (English/Telugu) with no effect on model prompting, tokenization, or request shaping.

---

## 2. Token Tax problem (context for this investigation)

**Token Tax** refers to the extra tokenization cost non-English languages often incur with LLM tokenizers (typically BPE-based). For the same semantic content, text in scripts such as Telugu can produce substantially more tokens than English. This can increase:
- API cost (priced per token),
- latency (more tokens to process/generate),
- context-window pressure (fewer messages fit), and
- truncation/error risk when limits are token-based.

This investigation evaluates whether TinyChat/Simran AI has any mechanism to measure, reduce, or manage that overhead. (No external tokenization experiments were run; this report is based on repository evidence.)

---

## 3. TinyChat / Simran AI overview

### What it is (verified)
- A desktop chat application with a local FastAPI backend and OpenAI chat integration code.
- README states: “Simran AI is a local-first Linux desktop assistant project…” and “Phase 3 backend/AI integration is implemented in code, but **not marked complete** until a real configured OpenAI API request is successfully verified end-to-end.” (`README.md:1-7`)

### Primary purpose (verified)
- Provide a local desktop chat UI that can send user messages to a backend and display AI responses; persist chat history/settings locally in SQLite. (`README.md:9-56`)

### What is not implemented (per README, consistent with code)
- Real OpenAI E2E verification with configured key, speech/STT/TTS/wake word, desktop automation tools, tasks/reminders engine, persistent notes, permission/confirmation system, streaming AI responses. (`README.md:58-66`)

---

## 4. Technical architecture

### 4.1 Components

| Layer | Technology | Key files |
|---|---|---|
| Desktop UI | PySide6 (Qt) | `desktop/app.py`, `desktop/window.py`, `desktop/components/chat_panel.py`, `desktop/pages/chat_page.py` |
| Desktop->Backend client | `httpx.Client` (sync) | `desktop/api_client.py` |
| Backend API | FastAPI + Uvicorn | `app/api/main.py`, `app/api/routes/chat.py`, `app/api/routes/health.py`, `app/api/routes/settings.py`, `app/api/schemas.py`, `app/api/deps.py` |
| Chat orchestration | Python service | `app/services/chat_service.py` |
| AI provider integration | OpenAI Python SDK (`AsyncOpenAI`) | `app/services/ai_service.py` |
| Config | `pydantic-settings`, `.env` | `app/config.py`, `.env.example` |
| Persistence | SQLite + SQLAlchemy | `app/db/session.py`, `app/db/init_db.py`, `app/db/models/chat_message.py`, `app/db/models/app_state.py` |
| Tests | pytest (+ pytest-qt-style offscreen usage) | `tests/test_ai_service.py`, `tests/test_api.py`, `tests/test_desktop_backend_integration.py`, etc. |

### 4.2 End-to-end request flow (verified)

#### Desktop path (default)
1. `app/main.py:main()` launches desktop (`desktop/app.py:run()`), initializes DB (`init_db_for_settings`) and creates `MainWindow`. (`app/main.py:11-18`, `desktop/app.py:23-45`)
2. `MainWindow` selects backend: explicit backend > injected `chat_service` > `SimranApiClient`. (`desktop/window.py:53-61`)
3. `ChatPanel.on_send_clicked()` validates non-empty input, disables input, runs `self.chat_service.submit_user_message(text)` in a background `QThread`. (`desktop/components/chat_panel.py:262-309`)
4. `SimranApiClient.submit_user_message()` POSTs JSON `{"message": content}` to `POST /api/v1/chat` on `http://{api_host}:{api_port}` using `httpx.Client`. (`desktop/api_client.py:19-37`, `desktop/api_client.py:111-131`)
5. On success it parses `user_message` and `assistant_message` and updates the transcript; on error it shows an honest error notice (no fake assistant). (`desktop/components/chat_panel.py:279-309`, `desktop/api_client.py:39-66`)

#### API path
1. FastAPI app created in `create_app()`; CORS restricted to localhost origins; routers mounted (`/health`, `/api/v1/chat`, `/api/v1/settings`); DB initialized in lifespan. (`app/api/main.py:29-114`)
2. `POST /api/v1/chat` (`create_chat_message`) strips message, rejects empty, constructs `AIService(settings)`, calls `chat_service.create_ai_reply(...)`, returns both messages. (`app/api/routes/chat.py:37-55`)
3. `ChatService.create_ai_reply()` cleans/stores user message, builds context via `get_context_messages()`, ensures latest user message is included, calls `ai_service.generate_reply(context)`, stores assistant reply, returns result. If AI fails, exception propagates and no assistant message is stored. (`app/services/chat_service.py:179-201`)
4. `AIService.generate_reply()` builds payload `[system_prompt, *messages]` and calls `client.chat.completions.create(model=..., messages=..., temperature=0.7)`. It extracts text content and returns `AIReply`. Errors mapped to `AIRequestError`/`AIConfigurationError`. (`app/services/ai_service.py:67-165`)

#### Persistence
- Messages are stored in `chat_messages` (`id`, `role`, `content` Text, `created_at`). (`app/db/models/chat_message.py:14-29`)
- Settings are stored in `app_settings` key/value table. (`app/db/models/app_state.py:14-29`)
- DB URL default is SQLite `sqlite:///data/simran.db`. (`app/config.py:17-19`, `.env.example:19-21`)

### 4.3 Actual architecture (observed)
- The desktop UI is coupled to the chat backend by a **duck-typed interface** (`submit_user_message`, `list_messages`, `clear_messages`, `backend_status`) implemented by both `ChatService` and `SimranApiClient`. (`desktop/window.py:53-61`, `desktop/api_client.py:68-131`, `app/services/chat_service.py:146-201`)
- The FastAPI chat route instantiates `AIService` per request (no singleton). (`app/api/routes/chat.py:51`)
- There is no queue, streaming, batching, or background model worker; requests are synchronous from the API handler perspective (async OpenAI call awaited). (`app/api/routes/chat.py:37-55`, `app/services/ai_service.py:86-92`)

---

## 5. Model and tokenizer details

### 5.1 Model configuration (verified)
- Default model: `openai_model = "gpt-4o-mini"` (`app/config.py:77`, `.env.example:27`).
- API key: `OPENAI_API_KEY` from env/.env only (`app/config.py:76`, `.env.example:25`).
- Timeout: `AI_REQUEST_TIMEOUT` default 30.0 seconds (`app/config.py:78`, `.env.example:28`).
- Context limit: `MAX_CONVERSATION_MESSAGES` default 20 (message count). (`app/config.py:79`, `.env.example:29`)
- API call parameters used: `model`, `messages`, `temperature=0.7` only. (`app/services/ai_service.py:87-92`)

### 5.2 Tokenizer / token handling (verified absence)
- No tokenizer library in dependencies (`requirements.txt`, `pyproject.toml` contain PySide6, FastAPI, uvicorn, pydantic-settings, SQLAlchemy, openai, httpx; no `tiktoken`, no `transformers`, no `sentencepiece`).
- No code references to `token`, `tiktoken`, `tokenizer`, `usage`, `prompt_tokens`, `completion_tokens` in `app/`, `desktop/`, `tests/` (only unrelated `Theme tokens` docstring in `desktop/styles/theme.py:1`).
- `AIService` does not read `response.usage` or any token-count fields; it only extracts message text content. (`app/services/ai_service.py:146-165`)
- No max-token output limit is set in the OpenAI request. (`app/services/ai_service.py:87-92`)

### 5.3 Prompt construction (verified)
- System prompt is fixed English text:
  - “You are Simran, a helpful personal desktop assistant. Be clear, concise, friendly, and practical. If the user asks you to perform desktop actions that are not available, explain honestly what is currently supported.” (`app/services/ai_service.py:78-83`)
- Message payload is `[{role: "system", content: system_prompt}, *context_messages]`. (`app/services/ai_service.py:84`)
- No language detection, no Telugu-specific prompt, no translation, no script normalization, no system prompt customization from settings. (`app/services/ai_service.py`, `app/services/chat_service.py`)

---

## 6. Multilingual handling

### 6.1 Evidence found

| Area | Evidence | File / location |
|---|---|---|
| UI language preference exists | `SUPPORTED_LANGUAGES = {"english": "English", "telugu": "Telugu"}`; default `"english"`; persisted as `ui.language` | `app/services/settings_service.py:17-18`, `28`, `96-116`, `116-148` |
| Settings API exposes language | `ui.language` included in GET/PUT responses; supported languages listed | `app/api/routes/settings.py:40-49`, `60-87` |
| Desktop settings page shows language combo | `Language preference` combo populated with supported languages | `desktop/pages/settings_page.py:76-90`, `167-182` |
| Tests cover Telugu preference persistence | API/settings/desktop tests set language to Telugu | `tests/test_api.py:166-172`, `tests/test_desktop_app.py:92-99` |
| User text accepted as UTF-8 string | Chat API schema accepts `message: str` (min 1, max 4000 chars) and strips whitespace | `app/api/schemas.py:31-41` |
| Message content stored as Text | SQLAlchemy `content = mapped_column(Text, nullable=False)` | `app/db/models/chat_message.py:21` |

### 6.2 How English is handled (verified)
- No special English-specific logic. English text is treated as plain string content, same as any other input. System prompt is English. (`app/services/ai_service.py:78-92`, `app/api/schemas.py:31-41`)

### 6.3 How Telugu script is handled (verified)
- **No Telugu-specific handling in runtime code.** The only “Telugu” references are language preference labels/validation in settings (UI/config). (`app/services/settings_service.py:17`, `app/api/routes/settings.py:48`, `desktop/pages/settings_page.py:76-87`)
- If a user sends Telugu script in chat, it would be accepted if non-empty and <= 4000 chars, stored as UTF-8 text in SQLite, included in context messages, and sent to OpenAI unchanged. (Inferred from generic string flow: `app/api/schemas.py:31-41`, `app/services/chat_service.py:85-88`, `app/services/ai_service.py:84-92`, `app/db/models/chat_message.py:21`.)
- No evidence of Telugu-specific token measurement, normalization, segmentation, transliteration, or prompt adaptation.

### 6.4 How Romanized Telugu is handled (verified)
- **No Romanized Telugu handling.** No mention of “romanized”, “transliteration”, “Latin”, or language detection in code. Romanized Telugu would be treated as ordinary text (same path as above).

### 6.5 Multilingual handling assessment
- **Language preference is metadata/UI-only.** It does not alter:
  - system prompt (`app/services/ai_service.py:78-84` has no settings/language input),
  - model selection (`app/config.py:77` fixed default; no per-language model),
  - tokenization/counting (none exists),
  - context windowing (count-based only), or
  - message formatting.

---

## 7. Existing optimization mechanisms

### 7.1 Mechanisms present (but not Token-Tax-specific)

| Mechanism | Status | Evidence | Token-Tax relevance |
|---|---|---|---|
| Message-count context window | Implemented | `get_context_messages()` limits to `max_conversation_messages` (default 20), filters to user/assistant, returns last N. `app/services/chat_service.py:131-144`; config `MAX_CONVERSATION_MESSAGES=20` in `app/config.py:79`, `.env.example:29` | Indirect/weak. Limits number of messages, **not tokens**. A Telugu conversation can exceed token budget sooner than English at same message count. |
| Input max length (chars) | Implemented | `ChatRequest.message` has `max_length=4000` + non-blank validator. `app/api/schemas.py:31-41` | Not token-aware. 4000 chars of Telugu may map to many more tokens than 4000 chars of English; also can be more restrictive/less predictable. |
| Empty/blank validation | Implemented | Schema validator and service `_clean_content()` reject empty content. `app/api/schemas.py:35-41`, `app/services/chat_service.py:76-83` | No Token-Tax impact. |
| No fake assistant on failure | Implemented | On AI error, exception propagates; user message stored but assistant not stored. `app/services/chat_service.py:179-201`, `app/api/routes/chat.py:51-55`, tests in `tests/test_api.py:133-150` | Reliability only. |
| Local persistence of history | Implemented | SQLite chat messages stored/retrieved. `app/services/chat_service.py:98-129` | No optimization; can grow history. |
| Timeout/error handling | Implemented | Maps OpenAI auth/rate-limit/timeout/connection/bad-request errors. `app/services/ai_service.py:93-144` | Reliability only. |
| Request runs in background thread (desktop) | Implemented | `QThread` worker prevents UI freeze. `desktop/components/chat_panel.py:26-95`, `236-261` | UX only. |

### 7.2 Token-Tax-specific mechanisms checked

| Mechanism | Evidence | Status |
|---|---|---|
| Token counting (pre-request) | No tokenizer/usage code found; no deps | **Not implemented** |
| Token usage logging/metrics (post-response) | Response usage not read; only text extracted | **Not implemented** |
| Token-budgeted context trimming | Context trimmed by message count only | **Not implemented** (count-based only) |
| Prompt compression/summarization | No summarization code | **Not implemented** |
| Model-call reduction/caching/dedup | Every send calls OpenAI; no cache | **Not implemented** |
| Language-aware routing/model selection | Single configured model; language pref unused in AI path | **Not implemented** |
| Script-aware preprocessing (normalization/transliteration) | None | **Not implemented** |
| Streaming to reduce perceived latency | No streaming; README lists as not implemented | **Not implemented** |
| `max_tokens` / output limiting | Not passed to OpenAI call | **Not implemented** |

---

## 8. Experimental evidence available

### 8.1 Automated tests (code-observed)
- Tests exist for AI service behavior, API routes, config, DB, desktop UI, and desktop-backend integration (`tests/`).
- OpenAI calls are mocked in tests (`tests/test_ai_service.py` uses fake client; `tests/test_api.py` monkeypatches `AIService`). (`README.md:187-194`, `tests/test_ai_service.py:46-88`, `tests/test_api.py:19-36`)
- No tests measure tokens, multilingual tokenization, Telugu script handling, Romanized Telugu, or cost/latency.

### 8.2 Real E2E / runtime evidence
- README explicitly states real OpenAI E2E verification with configured API key is pending. (`README.md:5-7`, `58-60`)
- No benchmark scripts, no telemetry logs, no token-usage datasets, no latency/cost reports found in repository.

### 8.3 Evidence available for Token Tax question
- **Direct experimental evidence:** none.
- **Code evidence:** sufficient to conclude no token-tax measurement/optimization is implemented.

---

## 9. Technical limitations (relevant to Token Tax)

1. **No token observability.** The system cannot detect that Telugu input costs more tokens because it never counts tokens or reads OpenAI usage. (`app/services/ai_service.py:86-165`)
2. **Character limit is not token-safe.** API accepts up to 4000 chars (`app/api/schemas.py:32`); token count for the same char budget varies widely by language/script.
3. **Context window is message-count-based, not token-budgeted.** `MAX_CONVERSATION_MESSAGES` defaults to 20 (`app/config.py:79`, `app/services/chat_service.py:131-144`), which can overflow model context or become expensive for token-dense languages.
4. **No output token cap.** OpenAI request omits `max_tokens` (`app/services/ai_service.py:87-92`), so response size/cost is unconstrained by app.
5. **Language preference has no runtime effect on AI behavior.** Telugu selection does not change prompt/model/context strategy (`app/services/settings_service.py:17`, `app/services/ai_service.py:67-92`).
6. **English-only system prompt.** Fixed prompt may be suboptimal for Telugu-first interactions; also adds fixed prompt tokens each request (`app/services/ai_service.py:78-84`).
7. **No caching/dedup/summarization.** Every message triggers a full model call with reconstructed context (`app/services/chat_service.py:179-201`).
8. **No streaming.** Users bear full latency; not a token-tax fix but relevant to perceived cost/latency. (`README.md:65`)
9. **Potential context duplication risk is partially guarded but architecture is fragile.** Code appends the last user message if missing (`app/services/chat_service.py:190-194`); this indicates context assembly is manual and not token-aware.
10. **Model is external and tokenizer-dependent.** The app uses `gpt-4o-mini` by default (`app/config.py:77`) but has no abstraction for tokenizer-aware adapters per language/model.

---

## 10. Future research opportunities (possible, not implemented)

> These are research/engineering options only; none are present in the current codebase.

1. **Add token instrumentation (prerequisite).** Capture `response.usage` from OpenAI responses and log/store prompt/completion/total tokens per request (by language/script tag).
2. **Build a Token Tax benchmark harness.** Create a parallel corpus (English, Telugu script, Romanized Telugu) with equivalent meaning; measure tokens, latency, and cost per prompt/response using the configured model.
3. **Token-budgeted context packing.** Replace message-count truncation with tokenizer-based budget (e.g., keep system + latest N messages within a token limit).
4. **Language-aware prompt strategy.** If UI language is Telugu, optionally adapt system instructions / response language; evaluate effect on output token length and quality.
5. **Input/output guardrails by tokens.** Enforce token-based request limits and set `max_tokens`/response caps based on use case.
6. **Compression/summarization for long history.** Summarize older turns to reduce repeated context tokens, especially for token-dense scripts.
7. **Caching.** Cache identical requests or deterministic system/tool metadata where safe; consider provider-side prompt caching if available (requires measurement).
8. **Script normalization/transliteration experiments.** Evaluate whether Romanized Telugu vs Telugu script changes token count/quality for the target model; only adopt with evidence.
9. **Model comparison.** Compare `gpt-4o-mini` against other models for Telugu tokenization efficiency and quality.
10. **Observability schema.** Extend DB schema to store per-message token metrics and language label (requires migration/design).

---

## 11. Source-code references

### Core files inspected
- `README.md`
- `pyproject.toml`, `requirements.txt`, `.env.example`
- `app/config.py`
- `app/main.py`
- `app/api/main.py`, `app/api/deps.py`, `app/api/schemas.py`
- `app/api/routes/chat.py`, `app/api/routes/health.py`, `app/api/routes/settings.py`
- `app/services/ai_service.py`, `app/services/chat_service.py`, `app/services/settings_service.py`
- `app/db/session.py`, `app/db/init_db.py`, `app/db/models/chat_message.py`, `app/db/models/app_state.py`
- `desktop/app.py`, `desktop/window.py`, `desktop/api_client.py`, `desktop/components/chat_panel.py`, `desktop/pages/chat_page.py`
- `tests/test_ai_service.py`, `tests/test_api.py`, `tests/test_desktop_backend_integration.py` (plus test inventory)

### Key evidence locations (quick index)
- **No tokenizer/token usage in code:** repo-wide search for `token|tiktoken|usage|tokenizer|prompt_tokens|completion_tokens` returned only `desktop/styles/theme.py:1` ("Theme tokens..." docstring).
- **OpenAI call shape (no usage capture, no max_tokens):** `app/services/ai_service.py:67-165` (esp. 87-92 create call, 146-165 extract content only).
- **System prompt (English-only):** `app/services/ai_service.py:78-84`.
- **Context window by message count:** `app/services/chat_service.py:131-144`; config `app/config.py:79`.
- **Character limit on input:** `app/api/schemas.py:31-41`.
- **Language preference only (English/Telugu):** `app/services/settings_service.py:17, 96-148`; `app/api/routes/settings.py:24-87`; `desktop/pages/settings_page.py:76-90`.
- **Desktop uses backend API client by default:** `desktop/window.py:53-61`; `desktop/api_client.py:111-131`.
- **No streaming/caching/summarization:** absence across `app/services/ai_service.py`, `app/services/chat_service.py`, `app/api/routes/chat.py`; README notes streaming not implemented (`README.md:65`).

---

## 12. Questions requiring further verification

1. **Naming/target confirmation:** Is “TinyChat” the intended name for this Simran AI codebase, or is there a different TinyChat codebase?
2. **Real model behavior for Telugu:** With a real `OPENAI_API_KEY`, how many prompt/completion tokens does `gpt-4o-mini` consume for equivalent English vs Telugu-script vs Romanized Telugu prompts?
3. **Context overflow risk:** At default `MAX_CONVERSATION_MESSAGES=20`, can Telugu conversations exceed model/context limits or produce degraded behavior sooner than English?
4. **Character limit adequacy:** Is the 4000-character API limit too permissive or too restrictive in token terms for Telugu script?
5. **Quality impact:** Does the fixed English system prompt affect response quality/language when users write in Telugu?
6. **Desktop runtime path in production:** Is the desktop intended to use the FastAPI backend (`SimranApiClient`) always, or also local `ChatService` mode? (Both interfaces exist.)
7. **Uncommitted work:** The worktree contains uncommitted/untracked files (`git status` shows modified `README.md` and many untracked files). Does this represent the intended baseline for the investigation?
8. **Real E2E status:** Has any real OpenAI E2E test been run outside this environment? README marks it pending.

---

## Evidence classification (required)

### A. Verified existing features
- PySide6 desktop UI + FastAPI backend + SQLite persistence exist in code. (`README.md`, `app/api/main.py`, `desktop/window.py`, `app/db/*`)
- OpenAI chat-completions integration exists via `AsyncOpenAI` with env-configured key/model/timeout. (`app/services/ai_service.py:8-12, 49-92`, `app/config.py:75-79`)
- Conversation context is passed to model as system + recent user/assistant messages. (`app/services/ai_service.py:78-92`, `app/services/chat_service.py:131-201`)
- Message-count context limiting (`MAX_CONVERSATION_MESSAGES`, default 20) exists. (`app/config.py:79`, `app/services/chat_service.py:131-144`)
- Character-length input validation (`max_length=4000`) exists. (`app/api/schemas.py:31-41`)
- Language preference supports `english` and `telugu` as a stored UI setting. (`app/services/settings_service.py:17`, `app/api/routes/settings.py:40-49`)
- No fake assistant response is stored on AI failure (code + tests). (`app/services/chat_service.py:179-201`, `tests/test_api.py:133-150`)
- OpenAI usage is mocked in tests; real-key E2E is marked pending in README. (`tests/test_ai_service.py`, `tests/test_api.py`, `README.md:5-7`)

### B. Features partially implemented
- **Multilingual support (UI preference only):** language selection exists, but it does not affect AI prompting, tokenization, or request handling. (`app/services/settings_service.py:17`, `app/services/ai_service.py:78-92`)
- **Context management (basic):** message-count window exists, but no token-aware budgeting/summarization. (`app/services/chat_service.py:131-144`)
- **AI backend integration:** implemented in code but real E2E not verified per README. (`README.md:5-7`)

### C. Features not implemented
- Token counting/tokenizer integration (`tiktoken`/equivalent). (no deps/code)
- Token usage capture/reporting (`prompt_tokens`, `completion_tokens`, total). (`app/services/ai_service.py:146-165`)
- Token-budgeted truncation or prompt compression. (`app/services/chat_service.py:131-144` only count-based)
- Caching/deduplication of model calls. (`app/services/chat_service.py:179-201`)
- Language-aware model/prompt routing. (`app/services/ai_service.py:78-92`)
- Telugu-script/Romanized-Telugu-specific handling or optimization. (no code references beyond settings label)
- Streaming responses. (`README.md:65`, `app/services/ai_service.py:87-92`)
- Benchmarks/telemetry for multilingual token cost/latency. (no files/tests)

### D. Possible future improvements (not implemented)
- Add token usage instrumentation and per-language metrics.
- Build English/Telugu-script/Romanized-Telugu token-cost benchmark.
- Implement token-budgeted context packing and output caps.
- Evaluate summarization/compression for long histories.
- Evaluate language-aware prompts/models and measure quality vs token cost.

---

## Final note on evidence discipline

This report makes no claim that TinyChat/Simran AI reduces Token Tax. The repository evidence shows generic UTF-8 text passthrough to OpenAI with count/character limits only; no tokenization or multilingual optimization mechanism was found.
