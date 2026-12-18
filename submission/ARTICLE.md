# I Built an AI Agent That Learns From Every Reply With Hindsight Memory

Every social media AI tool promises faster replies. Almost none of them get smarter after you correct them.

That gap is why I built **PulseMind** for HackwithHyderabad 4.0. Managing replies for a startup or creator brand means handling repeat context: a customer who hit a sizing issue last month, a shipping delay needing a real next step, or a brand rule like dropping emojis on complaint replies. Stateless prompt templates forget all of it once a session ends.

## Why Stateless Bots Fail

Most engagement bots treat every comment as an isolated text completion. When you rely only on a static prompt and a comment table, two problems show up immediately:

1. **No episodic continuity across followers.** The bot cannot recall that a repeat customer already received a size exchange a few weeks back.
2. **No behavioral feedback loop.** Clicking "Reject" or rewriting a draft fixes one reply, then vanishes. The next draft repeats the exact same mistake.

To improve over time, an engagement agent needs persistent memory isolated per brand, plus a feedback loop that writes approvals, rejections, and edits back into memory.

## How Hindsight Memory Changes It

In PulseMind, SQLite (`backend/app/db.py`) stores only relational app data—inboxes, drafts, ledger counts, and experiment runs. All engagement memory lives in **Hindsight** (`hindsight-client` in `backend/app/memory.py`), with one isolated bank per brand (`brand-urbanthread`, `brand-brewbox`). Switching brands clears all UI state and swaps banks so context never leaks.

PulseMind stores and retrieves **three memory levels** inside each brand's Hindsight bank:

1. **Interaction history (`backfill_brand_memory` and `record_decision`):** Past comments, brand tone, and approved outcomes are retained with timestamps so drafts recall follower history.
2. **Failure memory:** Clicking **Reject** or logging a negative reaction retains a `FAILURE TO AVOID` entry capturing what failed and what worked instead.
3. **Voice lessons from edits (`app/voice.py`):** On non-trivial edits (`similarity <= 0.95`), deterministic diff features (word, emoji, exclamation deltas, greeting/sign-off changes, normalized edit distance) feed Groq to extract one short style rule. PulseMind deduplicates or marks `"Reinforced:"` in Hindsight, then recalls up to 5 rules per draft (follower facts override general rules).

## A Real Example: Ravi's Sizing Follow-Up

Our synthetic demo brand `UrbanThread` includes a repeat follower named **Ravi** (`@ravi_sharma`). Earlier (`ut-c-001`), Ravi commented: *"Bought the Heavyweight Tee in size M and it runs way too small around the shoulders."* A rigid size-chart reply (*"Per our size chart, all measurements are listed before checkout and shrinks vary by wash."*) was marked **rejected**, and the brand retained the fix—offering a free size L exchange—plus his follow-up appreciation when size L fit cleanly.

When Ravi returns (`ut-c-051`: *"Hey! Thinking of ordering the new Sand Crewneck Tee—should I grab M or size up to L?"*), a stateless no-memory draft only knows general brand tone. With Hindsight recall active, PulseMind retrieves Ravi's past records—such as *"Ravi received a size L exchange for a Heavyweight Tee and expressed satisfaction with the fit and fabric quality"* and *"Ravi reported that the Heavyweight Tee in size M runs too small around the shoulders"*—cites them by index in **Memory trail**, and explains in **Why this reply** how past fit shaped the reply.

## What Failed or Surprised Me

Testing against real APIs surfaced three honest constraints right away:

- **Groq free-tier limits:** Running our two-arm A/B experiment (`app/experiment.py`) quickly hit Groq's daily cap (`100` RPD on `openai/gpt-oss-120b`), triggering fallback models (`openai/gpt-oss-safeguard-20b`, `openai/gpt-oss-20b`, `allam-2-7b`). In saved quick run `4b7d50f63130` (`2` rounds × `3` comments, `8` rate-limit hits over `1417.31s`), fallback models handled every call, so PulseMind automatically marked the run `"MIXED MODELS - not a fair comparison"`. That makes the run inconclusive—and keeping that warning visible mattered more than hiding it.
- **Hindsight consolidation latency:** Because Hindsight consolidates retained memories asynchronously in the background, immediate recalls right after `retain` can miss brand-new facts unless you wait or poll briefly.
- **Separating simulated vs. human metrics:** Keeping `simulated_reviewer` runs isolated from `human` decisions in `/ledger/stats` prevented synthetic experiment batches from skewing real operator charts.

## What I Would Build Next

Today, PulseMind runs on synthetic demo brands (`UrbanThread`, `BrewBox`) plus manual comment entry (`+ New`), with an LLM judge for A/B experiments. Next, I would add a **YouTube Data API read connector**, a **Meta Graph API connector** for live Instagram comments and DMs, workspace auth, and fair single-model experiments without rate-limit mixing.

Repo: https://github.com/mohan21o6/Pulsemind  
Live demo: [TODO: live demo link]
