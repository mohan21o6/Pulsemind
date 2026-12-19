# PulseMind

> **Other tools reply. PulseMind learns which replies work, from every outcome, and shows the numbers.**

| Resource | Link |
| --- | --- |
| GitHub repo | https://github.com/mohan21o6/Pulsemind |
| Live demo | [https://pulsemind-coral.vercel.app] |
| Demo video | [https://youtu.be/S-8QB499GII?si=L56gITaWtQa8HuEO] |
| Article | [https://medium.com/@rajesh955321/i-built-a-social-media-agent-that-learns-from-every-reply-using-hindsight-3feee070ea5c] |
| Social post (LinkedIn) | [https://lnkd.in/p/dcJE2_6B] |
| Reddit post | [https://www.reddit.com/r/SideProject/s/bQ8T3gJTbr] |

## Problem & Overview

Social media teams and creators answer hundreds of comments and DMs with stateless templates, repeating past sizing, shipping, and tone mistakes because replies have no memory across sessions.

PulseMind pairs **persistent, brand-isolated memory** ([Hindsight](https://hindsight.ai/oss)) with **Groq LLM drafting**, a **self-evaluation feedback loop**, and **voice learning from human edits**—and tracks approval rate, edit rate, and normalized edit distance over time.

## How Hindsight Memory Is Used

- **Tenant isolation**: One Hindsight memory bank per brand (`brand-<brand_id>` via `_bank_id` and `ensure_bank` in `backend/app/memory.py`). Switching brands clears UI state (`frontend/src/App.tsx`) and never crosses banks; `delete_bank` + `services.reset_demo_data` only touch demo brands (`urbanthread`, `brewbox`).
- **Retain (`backend/app/memory.py`, `backend/app/services.py`, `backend/app/voice.py`)**:
  - Historical backfill (`services.backfill_brand_memory` -> `memory.retain_batch`) retains brand tone, past interactions, and outcomes.
  - Decision outcomes (`services.record_decision` -> `memory.retain`) store approvals, edits, and rejections/negative reactions (`FAILURE TO AVOID ...`).
  - Voice lessons from edits (`voice.analyze_and_retain_edit` -> `memory.retain`) extract one short rule on non-trivial edits (`similarity <= 0.95`), dedupe or reinforce via `voice._find_similar_lesson`, and retain with `metadata={"type": "voice_lesson", "category", "applies_to", "brand_id"}`.
- **Recall (`backend/app/services.py`, `backend/app/voice.py`)**:
  - `services.generate_draft` runs two separate Hindsight recalls per memory-assisted draft: (1) follower history & similar-comment outcomes via `memory.recall`, and (2) brand voice lessons via `voice.recall_voice_lessons` (capped at 5; follower facts override general style rules).
  - Memory Explorer (`services.search_brand_memory` -> `memory.recall`) and `voice.get_brand_voice_lessons` query only the active brand's bank.
- **Reflect & fallback**: `memory.reflect` (`areflect`) is wrapped for bank synthesis; if Hindsight is unreachable (`memory.MemoryError`), `generate_draft` sets `memory_unavailable=true` / `voice_unavailable=true` and still returns a Groq draft.

## Architecture

```mermaid
flowchart LR
  UI["React + Vite Studio (Vercel)"] -->|REST / CORS| API["FastAPI Backend (Render)"]
  API -->|app data: inbox, drafts, ledger| DB[("SQLite (WAL)")]
  API -->|JSON drafting, edit analysis, judge| GROQ["Groq LLM API"]
  API -->|retain / recall / reflect / delete_bank| HS["Hindsight Cloud / Server"]
```

## Setup & Local Run (Windows PowerShell)

1. Copy `.env.example` to `.env` and fill in your values (never commit `.env`):
   ```powershell
   Copy-Item .env.example .env
   ```
   Environment variable names (set values locally, never in frontend code):
   - Backend: `HINDSIGHT_BASE_URL`, `HINDSIGHT_API_KEY`, `GROQ_API_KEY`, `GROQ_MODEL`, `GROQ_FALLBACK_MODEL`, `EXPERIMENT_ROUNDS`, `EXPERIMENT_COMMENTS_PER_ROUND`, `ALLOWED_ORIGINS`, `DATABASE_URL`
   - Frontend: `VITE_API_URL`

2. Start the FastAPI backend:
   ```powershell
   cd backend
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   python scripts/seed.py
   uvicorn app.main:app --reload
   ```

3. Start the Vite frontend in a second terminal:
   ```powershell
   cd frontend
   npm install
   npm run dev
   ```

4. Open `http://localhost:5173` (defaults `VITE_API_URL` to `http://127.0.0.1:8000`).

## Screenshots

![Reply Studio side-by-side comparison for Ravi](docs/reply-studio.png)
*Reply Studio: Ravi selected with side-by-side generic vs. Hindsight memory drafts and referenced Memory trail items.*

![Why this reply, voice lessons applied, and lesson learned from edit](docs/why-and-lessons.png)
*Explainable memory & edit learning: Why this reply, applied voice-lesson chips, and the Lesson Learned card with normalized edit distance.*

![Insights KPI tiles and learning curves](docs/insights.png)
*Insights panel: real KPI tiles, approval/edit batch curve, no-memory vs. memory bars, simulated experiment edit metrics, and saved voice lessons.*

![BrewBox brand isolation view](docs/isolation.png)
*Brand isolation: switching to BrewBox loads its separate inbox and brand-specific Hindsight memory trail with zero UrbanThread leakage.*

## Band AI Desktop

We used Band AI Desktop to run an agent review (Express Reviewer) of the PulseMind GitHub repo and README, checking for missing documentation, setup instructions, screenshots, demo links and project requirements. Its suggestions guided our README and submission checklist.

![Band AI Desktop Express Reviewer session](docs/band-ai.png)
*Band AI Desktop: README review completed by Express Reviewer.*

## Submission Checklist

- [ ] GitHub repo set to Public (`https://github.com/mohan21o6/Pulsemind`)
- [x] `README.md` updated with architecture, setup, links table, and honest limitations
- [x] UI & Band AI screenshots saved in `docs/` and embedded in `README.md`
- [ ] Live demo deployed and link added (`[TODO: add Vercel link]`)
- [ ] Demo video recorded and link added (`[TODO: add video link]`)
- [x] Band AI Desktop review completed and documented (`docs/band-ai.png`)
- [ ] Article published (`submission/ARTICLE.md` drafted; `[TODO: add article link]`)
- [ ] Social post published (`submission/SOCIAL_POST.md` drafted; `[TODO: add post link]`)
- [x] Hindsight explanation prepared for submission form (`submission/SUBMISSION.md`)

## Honest Limitations

- **Synthetic data**: `UrbanThread` and `BrewBox` followers, comments, and historical decisions are fictional synthetic demo data.
- **Simulated reviewer**: The A/B experiment (`backend/app/experiment.py`) uses a Groq LLM judge evaluating a hidden rulebook—not real human operators or real followers.
- **Small mixed-model experiment runs**: Quick runs (`2x3` + held-out) hit Groq free-tier rate limits (`100` RPD on `openai/gpt-oss-120b`), triggered fallback models, and are explicitly flagged by the app as `"MIXED MODELS - not a fair comparison"`—making those runs inconclusive.
- **No live Instagram/Meta/YouTube connection yet**: Inbound comments are seeded or pasted manually via `+ New`; live connectors are on the roadmap.
- **Render free-tier caveats**: Render free disks are ephemeral (SQLite resets on redeploy/restart; startup seeds empty tables idempotently without auto-running Hindsight backfill—use **Demo Reset** or `POST /brands/{brand_id}/memory/backfill` after cold start) and free instances cold-start slowly.

## Deployment Config

- **Backend (Render)**: Configured via `render.yaml` (`rootDir: backend`, `pip install -r requirements.txt`, `uvicorn app.main:app --host 0.0.0.0 --port $PORT`).
- **Frontend (Vercel)**: Configured via `frontend/vercel.json` (root directory `frontend`, Vite build).

## Roadmap

- YouTube Data API read connector (pull channel comments into brand inbox)
- Meta Graph API connector (Instagram comments & DMs read/reply)
