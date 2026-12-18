# PulseMind — Demo Video Script

---

## Pre-Recording Checklist

- [ ] **Screen resolution:** 1920×1080 (100% browser zoom, dark OS notifications / DND turned ON).
- [ ] **Clean browser window:** Close unrelated tabs, bookmarks bar hidden, only PulseMind open (`http://localhost:5173` or `[TODO: live link]`).
- [ ] **Warm up backend first:** Call `GET /health` (or load the dashboard once) before hitting record so Render does not cold-start mid-take and SQLite/Hindsight banks are already seeded & backfilled.
- [ ] **DO NOT click during recording:** Do **not** click **Start Experiment** (takes minutes and can hit Groq rate limits) and do **not** click **Demo Reset** during the live recording—keep the studio deterministic.
- [ ] **Optional slide:** If you prepared a *Learning Ladder* slide, show it in the first 15 seconds; otherwise start directly on the live UI.

---

## 3-Minute Demo Script (with Timestamps & UI Clicks)

### 0:00 – 0:25 | Hook & Workspace Tour
- *(Optional: show Learning Ladder slide for 10s, else start directly in PulseMind UI.)*
- **Say:** "Other tools reply. PulseMind learns which replies work, from every outcome, and shows the numbers. Everything labeled here is synthetic demo data for two brands: `UrbanThread` and `BrewBox`."
- **Click/Point:** Point to the top bar (`PulseMind`, `SYNTHETIC DEMO DATA` badge, `startup` workspace badge, `Brand` dropdown) and the 3-column studio layout (**Inbox** left, **Reply Studio** center, **Insights** right).

### 0:25 – 1:10 | Ravi's Comment: Generic vs. Hindsight Memory
- **Click:** In the left **Inbox**, select **Ravi**'s comment (*"Hey! Thinking of ordering the new Sand Crewneck Tee—should I grab M or size up to L?"*).
- **Click:** Click **Compare: Without Memory vs With Memory**.
- **Say:** "On the left is a stateless draft with brand tone only. On the right, PulseMind ran two separate Hindsight recalls on `brand-urbanthread`—one for Ravi's history and similar outcomes, and one for brand voice lessons."
- **Scroll slightly in Center & Point:** Show **Memory trail** (purple dots + `Referenced` badge on Ravi's past size M issue / size L exchange) and the **Why this reply** box explaining how memory shaped the reply.

### 1:10 – 1:55 | Voice Learning From Edits
- **Click:** Click **Edit** under the **With Hindsight memory** draft.
- **Type:** Shorten the reply cleanly (for example, remove extra fluff or emojis while keeping the direct size L advice) and click **Save Edit** (keep **Reaction** at `positive`).
- **Say:** "Saving an edit does two things: it retains the outcome into Hindsight, and `app/voice.py` computes deterministic diff features—word delta, emoji delta, normalized edit distance—extracts one short style rule, and stores it."
- **Point:** Show the **Outcome saved to Hindsight memory** toast, the **Lesson learned from your edit** card (with category chip & normalized edit distance), and **Voice Lessons** in the right **Insights** panel updating.

### 1:55 – 2:25 | Rejection = Failure Memory
- **Click:** Select another `new` comment in **Inbox** (e.g., Priya Nair's sizing comment or Kabir's comment) and click **Compare: Without Memory vs With Memory**.
- **Click:** Change **Reaction** dropdown to `negative`, then click **Reject**.
- **Say:** "When a draft fails, PulseMind doesn't silently discard it—it retains an explicit `FAILURE TO AVOID` memory in Hindsight so future drafts steer away from that mistake."

### 2:25 – 2:45 | Strict Multi-Brand Isolation
- **Click:** Use the **Brand** dropdown in the top bar to switch from `UrbanThread` to `BrewBox`.
- **Say:** "Switching brands immediately clears every piece of UI state and switches Hindsight banks from `brand-urbanthread` to `brand-brewbox`."
- **Click/Point:** Scroll to **Memory Explorer** (`bank: brand-brewbox`), search `Ravi`, and show zero UrbanThread results—only BrewBox coffee context exists here.

### 2:45 – 3:00 | Honest Closing & Roadmap
- **Point:** Expand or glance at **Learning Metrics** (`Source: human decisions` + simulated A/B section labeled `Simulated reviewer, synthetic data`).
- **Say:** "To be transparent: all brands and comments here are synthetic, our A/B experiment uses a simulated LLM judge—and quick runs under Groq free-tier limits are explicitly flagged when mixed models occur. Next up are live YouTube Data API and Meta Graph API connectors. Thanks!"

---

## 45-Second Short Version (Social / Reel)

- **0:00 – 0:10:** *(Show PulseMind 3-column UI)* "Most AI reply bots forget everything between sessions. PulseMind remembers every customer, failure, and edit using Hindsight memory."
- **0:10 – 0:22:** *(Select Ravi -> click Compare)* "Watch side-by-side: a generic draft vs. a Hindsight memory draft recalling Ravi's past size M return—complete with a clickable Memory trail and Why-this-reply explanation."
- **0:22 – 0:34:** *(Click Edit -> Save Edit)* "Edit a reply once, and PulseMind computes diff features, learns a brand voice rule, and remembers it next time—while rejections become `FAILURE TO AVOID` memories."
- **0:34 – 0:45:** *(Switch Brand to BrewBox -> search Memory Explorer)* "Every brand lives in its own isolated Hindsight bank. Synthetic demo today, YouTube and Meta connectors next—link in bio / post!"
