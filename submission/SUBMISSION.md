# PulseMind — HackwithHyderabad 4.0 Submission Package

> Copy-paste ready submission document. All placeholders requiring your live links or personal details are marked `[TODO: ...]`.

---

## Project Name & Tagline

- **Project Name:** PulseMind
- **Tagline:** Other tools reply. PulseMind learns which replies work, from every outcome, and shows the numbers.
- **Track:** Social Media Engagement Agent

---

## Problem

Social media teams, D2C brands, and creators reply to hundreds of comments and DMs across platforms every week, yet almost every drafting tool is stateless across sessions. When a repeat customer asks a sizing question or flags a shipping delay, generic AI drafters forget prior complaints, repeat rejected boilerplate, and miss tone preferences specific to each follower and brand. Teams end up manually rewriting the same fixes over and over without knowing whether their replies are actually improving. Without persistent per-brand memory and outcome tracking, engagement agents never learn from mistakes.

---

## Solution

PulseMind is a social media engagement studio that pairs persistent, brand-isolated memory from [Hindsight](https://hindsight.ai/oss) with Groq LLM drafting, a self-evaluation decision loop, and automated voice learning from human edits. For any comment, operators can compare a generic no-memory draft side by side against a memory-grounded draft that cites exact recalled memories (`why` + `memory_refs`) in a visual **Memory trail**. Every operator decision (**Approve**, **Edit**, **Reject**) and follower reaction is retained back into that brand's Hindsight bank—turning rejections into explicit failure warnings and edits into concise style lessons that shape future replies. The dashboard measures approval rate, edit rate, and normalized edit distance over time using real database decision batches.

---

## Who It Is For & Why They Would Pay

- **Target users:** D2C consumer startups (like our synthetic `UrbanThread` persona), creator-led subscription brands (`BrewBox`), and small boutique agencies managing multiple brand accounts.
- **Why they would pay:** Faster triage on repeat customer issues (sizing, shipping delays, product questions) without generic template backlash, brand-safe tenant isolation across client accounts, and a measurable reduction in manual copy-editing effort as the agent learns each brand's exact voice from real operator edits.

---

## How Hindsight Memory Is Used

PulseMind uses Hindsight (`hindsight-client` in `backend/app/memory.py`) as its persistent memory layer—SQLite stores only relational app data (`brands`, `followers`, `comments`, `drafts`, `experiment_runs`) and never fakes memory.

1. **Isolated banks:** Each brand maps to a dedicated bank `brand-<brand_id>` via `memory._bank_id` and `memory.ensure_bank` (`acreate_bank` if missing). Demo reset (`services.reset_demo_data`) calls `memory.delete_bank` (`adelete_bank`) only on `urbanthread` and `brewbox`.
2. **Retain (three write paths):**
   - *Backfill:* `services.backfill_brand_memory` calls `memory.retain_batch` (`aretain_batch`) to store brand tone, historical comments, and outcomes.
   - *Outcomes & failures:* `services.record_decision` calls `memory.retain` (`aretain`) after every decision; rejections and negative reactions are retained as explicit `"FAILURE TO AVOID ..."` facts.
   - *Voice lessons:* On edits (`similarity <= 0.95`), `voice.analyze_and_retain_edit` computes deterministic diff features, extracts one short style rule via Groq, deduplicates or marks `"Reinforced:"` via `voice._find_similar_lesson`, and calls `memory.retain` (`metadata={"type": "voice_lesson", "category", "applies_to", "brand_id"}`).
3. **Recall & UI transparency:**
   - `services.generate_draft` performs two separate Hindsight recalls: (1) follower history + similar-comment outcomes (`memory.recall` / `arecall`), and (2) brand voice lessons (`voice.recall_voice_lessons`, capped at 5 rules, where follower facts override general style rules). `memory.reflect` (`areflect`) is also wrapped for bank synthesis.
   - Recalled memories and cited `memory_refs` render in the **Memory trail** timeline, **Why this reply** (`<= 25` words), **Voice lessons applied** chips, and **Memory Explorer** (`services.search_brand_memory`).
4. **Fallback:** If Hindsight is unreachable, `generate_draft` catches `memory.MemoryError`, sets `memory_unavailable=true` / `voice_unavailable=true`, and still returns a Groq draft.

---

## Innovation

- **Outcome learning & failure memory:** Rejections and negative reactions are retained explicitly as `"FAILURE TO AVOID"` guidance rather than silent logs.
- **Voice learning from edits (`app/voice.py`):** Deterministic diff features (`SequenceMatcher` ratio, word/emoji/exclamation deltas, greeting/sign-off changes) plus Groq extract reusable imperative style rules (`tone`, `length`, `content`, `structure`, `politeness`) with deduplication/reinforcement.
- **Explainable memory:** Strict JSON drafting returns `why` and 0-indexed `memory_refs`, visually highlighted on the **Memory trail** alongside **Without memory** vs **With Hindsight memory** side-by-side comparison.
- **Strict multi-brand isolation:** Isolated Hindsight `brand-<brand_id>` banks, `brand_id`-scoped SQLite queries, and full React state clearing on brand switch in `frontend/src/App.tsx`.
- **Honest A/B evaluation harness (`app/experiment.py`):** Separates `simulated_reviewer` runs from `human` metrics, compares Arm A (no memory, no retain) against Arm B (isolated Hindsight bank learning solely from outcomes), tracks a held-out set before/after, and flags mixed-model fallback runs automatically.

---

## Tech Stack & Architecture Summary

- **Frontend:** React 18, TypeScript, Vite, Tailwind CSS, Recharts, Framer Motion (`frontend/`)
- **Backend:** Python, FastAPI, Uvicorn, Pydantic Settings, SQLAlchemy (`backend/`)
- **Memory:** Hindsight (`hindsight-client` async SDK against Hindsight Cloud or self-hosted server)
- **LLM:** Groq (`groq` async SDK, `openai/gpt-oss-120b` primary with automatic rate-limit/empty-response fallback chain in `backend/app/llm.py`)
- **App Database:** SQLite (`WAL` mode in `backend/app/db.py`) for inbox, drafts, ledger stats, and experiment run persistence (`backend/data/experiments/*.json`)

---

## How to Run Locally

```bash
# 1. Configure environment variables
cp .env.example .env
# Fill in HINDSIGHT_BASE_URL, HINDSIGHT_API_KEY, GROQ_API_KEY

# 2. Start backend
cd backend
python -m venv .venv
# Windows PowerShell: .\.venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python scripts/seed.py
uvicorn app.main:app --reload

# 3. Start frontend (new terminal)
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` (uses `VITE_API_URL`, defaulting to `http://127.0.0.1:8000`).

---

## Honest Limitations

- **Synthetic demo data:** `UrbanThread` and `BrewBox`, all 16 followers, and all seeded comments/historical decisions are synthetic data.
- **Simulated reviewer:** The A/B experiment uses a Groq LLM judge scoring against a hidden preference rulebook (`backend/app/experiment.py`), not real human operators or real followers.
- **Inconclusive quick experiment run:** Saved quick runs (`2` rounds × `3` comments + held-out set) hit Groq free-tier rate limits (`429`s) and used fallback models (`MIXED MODELS - not a fair comparison`), which the app and saved JSON explicitly warn about.
- **No live social API connections yet:** Inbound comments are seeded or entered manually via `+ New` (`POST /brands/{brand_id}/comments`); connectors are on the roadmap.
- **Ephemeral free-tier hosting caveats:** Free Render disks reset SQLite on redeploy/restart (startup seeds empty tables idempotently without auto-running Hindsight backfill; use **Demo Reset** or `/backfill`) and cold-start slowly.

---

## Roadmap

- **YouTube Data API read connector** to pull channel comments into each brand's inbox.
- **Meta Graph API connector** for live Instagram comments and DM read/reply workflows.
- **Authentication & multi-user RBAC** for agency/team workspaces.

---

## Band AI Desktop

[TODO: describe how Band AI desktop was used, add screenshot]

---

## Links

| Resource | Link |
| --- | --- |
| GitHub Repository | https://github.com/mohan21o6/Pulsemind |
| Live Demo | [TODO: add live demo URL] |
| Demo Video | [TODO: add demo video URL] |
| Article | [TODO: add published article URL] |
| Social Post | [TODO: add social post URL] |

---

## Team

- [TODO: add team member names, roles, and GitHub/LinkedIn handles]
