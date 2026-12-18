# PulseMind

> **Other tools reply. PulseMind learns which replies work, from every outcome, and shows the numbers.**

## Links

| Resource | Link |
| --- | --- |
| GitHub Repository | https://github.com/mohan21o6/Pulsemind |
| Live Demo | [TODO: add live demo URL] |
| Demo Video | [TODO: add demo video URL] |
| Article | [TODO: add published article URL] |
| Social Post | [TODO: add social post URL] |
| Submission Package | [submission/SUBMISSION.md](submission/SUBMISSION.md) |

## Problem & Solution

Social media teams and creators answer hundreds of comments and DMs with generic templates, repeating past sizing, shipping, and tone mistakes because replies have no memory across sessions.

PulseMind pairs **persistent, brand-isolated memory** ([Hindsight](https://hindsight.ai/oss)) with **Groq LLM drafting**, a **self-evaluation feedback loop**, and **voice learning from human edits**—and tracks approval rate, edit rate, and normalized edit distance over time.

## How Hindsight Is Used

- **Tenant isolation**: One Hindsight memory bank per brand (`brand-<brand_id>`). Switching brands never crosses banks.
- **Retain**:
  - Historical backfill (`POST /brands/{brand_id}/memory/backfill`) stores brand voice, past interactions, and outcomes.
  - Decision outcomes (`POST /drafts/{draft_id}/decision`) retain approvals, edits, and rejected failures (`FAILURE TO AVOID ...`).
  - Voice lessons from edits (`app/voice.py`) extract a concise style rule on non-trivial edits (`similarity <= 0.95`), dedupe/reinforce against existing lessons, and retain with `metadata={"type": "voice_lesson", "category", "applies_to"}`.
- **Recall**:
  - Two separate Hindsight recalls per memory-assisted draft: (1) follower history & past outcomes, and (2) brand voice edit lessons (capped at 5; follower facts override general style rules).
  - Memory Explorer (`GET /brands/{brand_id}/memory/search`) and `GET /brands/{brand_id}/voice/lessons` query the brand's Hindsight bank directly.
- **Reflect**: Wrapped in `app/memory.py` (`reflect(brand_id, question)`) via `areflect` for bank-level synthesis.
- **Self-evaluation & voice loop**: Every operator approval, edit, or rejection feeds back into Hindsight so future drafts cite specific memories (`why`, `memory_refs`) and reduce edit rate and edit distance.

## Architecture

```mermaid
flowchart LR
  UI["React + Vite Studio (Vercel)"] -->|REST / CORS| API["FastAPI Backend (Render)"]
  API -->|app data: inbox, drafts, ledger| DB[("SQLite (WAL)")]
  API -->|JSON drafting, edit analysis, judge| GROQ["Groq LLM API"]
  API -->|retain / recall / reflect / delete_bank| HS["Hindsight Cloud / Server"]
```

## Setup & Local Run

1. Copy `.env.example` to `.env` and fill in your credentials (`HINDSIGHT_BASE_URL`, `HINDSIGHT_API_KEY`, `GROQ_API_KEY`).
2. Backend:
   ```bash
   cd backend
   python -m venv .venv
   # Windows PowerShell: .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   python scripts/seed.py
   uvicorn app.main:app --reload
   ```
3. Frontend:
   ```bash
   cd frontend
   npm install
   npm run dev
   ```
4. Open `http://localhost:5173`. Optional: set `VITE_API_URL` in `frontend/.env` (default `http://127.0.0.1:8000`).

## Screenshots

[TODO: add UI screenshots to `docs/` (no screenshot image files are in `docs/` yet) and embed them here with relative paths.]

## Band AI Desktop

[TODO: describe how Band AI desktop was used, add screenshot]

## Honest Limitations

- **Synthetic data**: `UrbanThread` and `BrewBox` followers, comments, and historical decisions are fictional synthetic demo data.
- **Simulated reviewer**: The A/B experiment uses a Groq LLM judge evaluating a hidden rulebook—not real human operators or real followers.
- **Small sample experiments**: Standard runs use `6x5` (`30` training + `10` held-out); quick mode uses `2x3` (`6` training + `4` held-out). Single-run LLM variance applies.
- **Groq free-tier rate limits**: Free-tier daily quotas (`100` RPD on `openai/gpt-oss-120b` / fallback models) can trigger fallback models mid-run; runs that use non-primary models are explicitly flagged `"MIXED MODELS - not a fair comparison"` and are inconclusive.
- **No live social APIs yet**: Comments are seeded or added manually (`POST /brands/{brand_id}/comments`); live connectors are on the roadmap.
- **Render free-tier caveats**: Render free disks are ephemeral (SQLite resets on redeploy/restart; startup seeds empty tables idempotently without auto-running Hindsight backfill—use **Demo Reset** or `POST /brands/{brand_id}/memory/backfill` after cold start) and free instances cold-start slowly.

## Deployment Config

- **Backend (Render)**: Configured via `render.yaml` (`rootDir: backend`, `pip install -r requirements.txt`, `uvicorn app.main:app --host 0.0.0.0 --port $PORT`). Set `HINDSIGHT_BASE_URL`, `HINDSIGHT_API_KEY`, `GROQ_API_KEY`, `GROQ_MODEL`, `GROQ_FALLBACK_MODEL`, `ALLOWED_ORIGINS`, `EXPERIMENT_ROUNDS`, `EXPERIMENT_COMMENTS_PER_ROUND`.
- **Frontend (Vercel)**: Configured via `frontend/vercel.json` (root directory `frontend`, Vite build). Set `VITE_API_URL` (no API keys in frontend).

## Roadmap

- YouTube Data API read connector (pull channel comments into brand inbox)
- Meta Graph API connector (Instagram comments & DMs read/reply)
