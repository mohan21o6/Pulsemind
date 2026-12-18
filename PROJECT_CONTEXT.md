# PulseMind — Project Context

## Goal
PulseMind is a social media engagement agent that drafts replies to comments and DMs using persistent, brand-isolated memory from [Hindsight](https://hindsight.ai/oss) and learns from approval/engagement outcomes.

## Tech Stack
- **Backend**: Python 3.12, FastAPI, Uvicorn, Pydantic Settings
- **Memory**: Hindsight (`hindsight-client` Python SDK; one isolated memory bank per brand: `brand-<brand_id>`)
- **LLM**: Groq (`groq` Python SDK), primary `openai/gpt-oss-120b`, fallback `qwen/qwen3.8-27b` / `openai/gpt-oss-20b` / `allam-2-7b` / `openai/gpt-oss-safeguard-20b` (configurable via `GROQ_MODEL`, `GROQ_FALLBACK_MODEL`)
- **App Data**: SQLite (`backend/pulsemind.db`, WAL mode) via SQLAlchemy for brands, followers, comments, drafts, and experiment runs only (never used to fake memory)
- **Frontend**: Vite + React 18 + TypeScript + Tailwind CSS + Recharts + Framer Motion single-page studio (`frontend/`, API URL via `VITE_API_URL`)

## Key Architectural Decisions
- **Real Hindsight memory only**: No DB-backed memory fakes. Each brand gets its own isolated Hindsight bank (`brand-<brand_id>`). All DB queries filter by `brand_id`.
- **Config via `.env`**: API keys and model settings live in environment variables (`HINDSIGHT_API_KEY`, `HINDSIGHT_BASE_URL`, `GROQ_API_KEY`, `GROQ_MODEL`, `GROQ_FALLBACK_MODEL`). Frontend never holds API keys (`VITE_API_URL` only).
- **LLM resilience**: `app/llm.py` sets `max_tokens=2000`, `reasoning_effort="low"` for `gpt-oss` models, retries transient errors, skips 429 daily-limited (RPD) or 404 models immediately, and falls back across active Groq models on failure, tool errors, or empty text.
- **Grounded JSON drafting**: `services.generate_draft` requests strict JSON `{"reply", "why", "memory_refs"}` with one retry and plain-text fallback, persisting `why` and `memory_refs` on `Draft`.
- **Demo reset via `adelete_bank`**: `hindsight-client==1.3.2` provides `adelete_bank(bank_id)`, so `POST /dev/demo-reset` (requiring `{"confirm": true}`) deletes/recreates only `brand-urbanthread` and `brand-brewbox`, resets only demo SQLite rows, reseeds, and backfills.
- **Simulated A/B experiment**: `app/experiment.py` evaluates Arm A (no memory, no retain) vs Arm B (isolated bank learning from outcomes only) across 6 rounds x 5 comments + 10 held-out comments before/after using a hidden preference rulebook + Groq LLM judge, clearly tagged `decided_by="simulated_reviewer"` and separated from `human` stats in `/ledger/stats`.
- **Graceful Hindsight degradation**: Reply drafting (`POST /comments/{comment_id}/draft`) still returns a Groq draft with `memory_unavailable=true` if Hindsight is unreachable.
- **Strict UI tenant reset**: Switching brands in `App.tsx` immediately clears all brand-scoped UI state (comments, compare drafts, stats, experiment state, memory search results) and guards async responses with an active brand ref.

- **Voice Learning from Edits (`app/voice.py`)**: On `"edited"` decisions (`similarity <= 0.95`), deterministic diff features + Groq extract one imperative style rule, dedupe/reinforce, and retain into Hindsight (`type=voice_lesson`). Drafting performs a second voice-only Hindsight recall (max 5 lessons) while enforcing that follower-specific memories override general style rules.
- **Fairness & Persistence**: Drafts record both `model` and `judge_model`. Experiment runs save JSON snapshots to `backend/data/experiments/<run_id>.json`, expose `GET /experiment/latest`, and flag `"MIXED MODELS - not a fair comparison"` if any fallback model was used.

- **Deploy & CORS**: `ALLOWED_ORIGINS` configures FastAPI CORS. Startup seeds empty SQLite DB idempotently without auto-running Hindsight backfill. Configured for Render (`render.yaml`) and Vercel (`frontend/vercel.json`).

## Current Phase
- **Phase 5 Complete (Hackathon Demo Ready)**: UI restyled (`#0B1020` / `#131A2E`, 3-column responsive layout, Space Grotesk + Inter, Memory trail timeline, real-data KPI tiles), root `README.md` finalized with Mermaid diagram & honest limitations, deploy prep (`render.yaml`, `frontend/vercel.json`, `ALLOWED_ORIGINS`), and clean git commit created.
