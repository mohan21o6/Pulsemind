# PulseMind — Tasks

## Phase 1: Foundation & Smoke Verification
- [x] Create monorepo structure (`backend/`, `frontend/`, `README.md`, `.gitignore`, `.env.example`, `PROJECT_CONTEXT.md`, `TASKS.md`)
- [x] Configure backend dependencies (`requirements.txt`) and environment config (`app/config.py`)
- [x] Implement Hindsight memory wrapper (`app/memory.py`) using official `hindsight-client` SDK
- [x] Implement Groq LLM wrapper (`app/llm.py`) with retry and fallback model support
- [x] Implement FastAPI endpoints (`GET /health`, `POST /dev/memory-test`, `POST /dev/isolation-test`)
- [x] Implement `backend/scripts/smoke_test.py`
- [x] Run backend and verify Groq + health in `scripts/smoke_test.py` (`health` PASS, `Groq reachable` PASS with non-empty `'OK'`; Hindsight checks pending live Hindsight server at `HINDSIGHT_BASE_URL`)

## Phase 2: App Database, Synthetic Seed, Drafting & Self-Evaluation Loop (Backend Only)
- [x] Fix empty reply in `app/llm.py` (`max_tokens=2000`, `reasoning_effort="low"` for `gpt-oss` models, fallback on empty text)
- [x] SQLite app database via SQLAlchemy (`brands`, `followers`, `comments`, `drafts` in `app/db.py`, `app/models.py`) with `brand_id` tenant filtering
- [x] Synthetic seed data (`app/seed_data.py`, idempotent `scripts/seed.py`: UrbanThread + BrewBox, 8 followers & 60 comments each)
- [x] Memory backfill (`POST /brands/{brand_id}/memory/backfill` via `memory.retain_batch`)
- [x] Drafting, comparison, decision, inbox, and ledger endpoints (`POST /comments/{comment_id}/draft`, `POST /comments/{comment_id}/compare`, `POST /drafts/{draft_id}/decision`, `GET /brands/{brand_id}/ledger/stats`, `GET /brands/{brand_id}/inbox`)
- [x] End-to-end verification script (`backend/scripts/phase2_test.py`)
- [x] Run `phase2_test.py` end-to-end against live Hindsight Cloud (`https://api.hindsight.ai`) and Groq (`OVERALL PHASE 2 TEST: PASS`)

## Phase 3: Single-Page Frontend & Small Backend Additions
- [x] Add CORS (`http://localhost:5173`), `GET /brands`, `GET /brands/{brand_id}/followers`, `POST /brands/{brand_id}/comments`, `GET /brands/{brand_id}/memory/search`
- [x] Scaffold Vite + React + TypeScript + Tailwind + Recharts + Framer Motion app in `frontend/`
- [x] Implement TopBar (brand switcher clearing all brand state, workspace badge, `SYNTHETIC DEMO DATA` badge)
- [x] Implement Inbox panel (newest-first comments, status chips, `New comment` form)
- [x] Implement Reply Studio (side-by-side Without vs With Hindsight memory comparison, animated right card, Memories used panel, `memory_unavailable` banner, Approve/Edit/Reject + follower reaction + toast)
- [x] Implement Learning Curve panel (Recharts batch approval/edit line chart + with-memory vs without-memory bar chart + honest `"Make more decisions to see the curve"` empty state)
- [x] Implement collapsible Memory Explorer panel (`GET /brands/{brand_id}/memory/search`)
- [x] Verify `npm run build` passes with zero TypeScript errors and verify live HTTP + CORS flow against `http://localhost:5173` and `http://127.0.0.1:8000`
- [ ] Interactive Chrome DevTools browser verification (blocked: Chrome remote debugging `DevToolsActivePort` not active on host)

## Phase 4: Prompt Grounding, Demo Reset, Simulated A/B Experiment & UI Updates
- [x] Tighten reply prompt in `app/services.py` to return strict JSON (`reply`, `why`, `memory_refs`), validate/retry once, fall back cleanly, and persist `why` + `memory_refs` on `Draft`
- [x] Implement `memory.delete_bank` (using `hindsight-client` `adelete_bank`) and `POST /dev/demo-reset` (`confirm=true` required, deletes & recreates only demo banks, reseeds SQLite, reruns backfill)
- [x] Implement `app/experiment.py` simulated reviewer (LLM judge + hidden rulebook) and two-arm A/B experiment (Arm A no-memory vs Arm B isolated Hindsight bank, 6x5 rounds + 10 held-out before/after, honest caveats)
- [x] Add `POST /brands/{brand_id}/experiment/start`, `GET /experiment/{run_id}`, and separate `human` vs `simulated` (`arm_a`/`arm_b`) stats in `GET /brands/{brand_id}/ledger/stats`
- [x] Update Groq fallback chain in `app/llm.py` to handle 429 daily limits and unavailable models gracefully
- [x] Update Frontend (`ReplyStudio` "Why this reply" + highlighted `memory_refs`, `ExperimentPanel`, `TopBar` Demo Reset with confirm modal, `LearningCurvePanel` source label)
- [x] Run full 6x5 A/B experiment + demo reset + `phase2_test.py` + `npm run build`
- [x] Add exact `model`/`judge_model` tracking, `"MIXED MODELS - not a fair comparison"` warning, `EXPERIMENT_ROUNDS`/`EXPERIMENT_COMMENTS_PER_ROUND`, quick mode (`2x3`), saved JSON runs (`backend/data/experiments/<run_id>.json`), and `GET /experiment/latest`

## Phase 4B: Voice Learning from Edits
- [x] Implement `app/voice.py` (deterministic diff features, Groq style lesson extraction, Hindsight retention with dedupe/reinforcement, voice-only recall capped at 5, conflict rule)
- [x] Store `edit_distance` and `voice_lesson` on `Draft` with SQLite migration
- [x] Integrate voice lesson recall into `services.generate_draft` and voice extraction into `services.record_decision`
- [x] Add `GET /brands/{brand_id}/voice/stats` and `GET /brands/{brand_id}/voice/lessons`
- [x] Integrate `revised_text`, `edit_distance`, Arm B voice lesson retention, and per-round/held-out `avg_edit_distance` into `app/experiment.py`
- [x] Update frontend (`ReplyStudio` voice lesson chips + edit lesson card, `LearningCurvePanel` edit distance & edit rate chart, `VoiceLessonsPanel`, `ExperimentPanel` mixed-model banner + quick mode)
- [x] Run `backend/scripts/voice_test.py`, `phase2_test.py`, and `npm run build`

## Phase 5: UI Restyle, README, Repo Hygiene & Deploy Prep
- [x] Restyle frontend to dark-glow 3-column layout (`#0B1020`, `#131A2E`, `#26334F`, `#7C83FF`, `#3DDBB5`, `#FF9F6B`, `#FFC870`, `#FFB4BD`/`#3A1620`, Space Grotesk + Inter, Memory trail vertical timeline, 3 real-data KPI tiles)
- [x] Rewrite root `README.md` with pitch, Hindsight architecture/Mermaid, setup, screenshot placeholders, honest limitations, and roadmap
- [x] Add `ALLOWED_ORIGINS` CORS env var, idempotent empty-DB startup seeding (no auto backfill), `render.yaml`, and `frontend/vercel.json`
- [x] Verify repo hygiene (`.gitignore`, secret scan, `.env.example`, `git init` + initial commit) and run `npm run build` + `phase2_test.py`

## Roadmap (Future)
- [ ] YouTube Data API read connector
- [ ] Meta Graph API connector (Instagram comments & DMs)
