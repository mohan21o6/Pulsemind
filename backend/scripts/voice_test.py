"""Phase 4B verification script for Voice Learning from Edits."""

import asyncio
import os
import sys
import time
from pathlib import Path

import httpx

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import memory, voice  # noqa: E402
from app.db import SessionLocal, init_db  # noqa: E402
from app.llm import GroqLLMClient, LLMError  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Comment  # noqa: E402

API_BASE_URL = os.getenv("PULSEMIND_API_URL", "http://127.0.0.1:8000").rstrip("/")


def _banner(title: str) -> None:
    print(f"\n=== {title} ===")


async def _poll_voice_lesson(brand_id: str, needle: str, timeout_s: float = 20.0) -> list[str]:
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        lessons, _ = await voice.recall_voice_lessons(brand_id, "shipping delay reply")
        if any(needle.lower() in l.lower() for l in lessons):
            return lessons
        await asyncio.sleep(2.0)
    lessons, _ = await voice.recall_voice_lessons(brand_id, "shipping delay reply")
    return lessons


async def test_groq_analysis_failure_resilience() -> bool:
    """e) Failure of Groq during edit analysis must NOT break the decision endpoint."""
    _banner("e) Groq failure during edit analysis does not break decision endpoint")
    orig_chat = GroqLLMClient.chat_completion

    async def _fail_chat(self, *args, **kwargs):
        raise LLMError("Simulated Groq failure during edit analysis")

    # Create a temporary comment & draft directly via ASGITransport
    init_db()
    with SessionLocal() as db:
        db.add(
            Comment(
                id="ut-voice-err-test",
                brand_id="urbanthread",
                follower_id="ut-priya",
                platform="instagram",
                text="Testing resilience when Groq analysis fails.",
                status="new",
            )
        )
        db.commit()

    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver", timeout=60.0) as local_http:
            # First draft while Groq works
            d_resp = await local_http.post("/comments/ut-voice-err-test/draft?use_memory=false")
            draft_id = d_resp.json()["draft_id"]

            # Now break Groq for the edit analysis call
            GroqLLMClient.chat_completion = _fail_chat  # type: ignore[method-assign]
            dec_resp = await local_http.post(
                f"/drafts/{draft_id}/decision",
                json={
                    "decision": "edited",
                    "final_text": "Hey Priya, checking on this right now—DM us your order number.",
                    "follower_reaction": "positive",
                },
            )
            data = dec_resp.json()
            ok = (
                dec_resp.status_code == 200
                and data.get("decision") == "edited"
                and data.get("voice_lesson") is None
                and data.get("voice_lesson_status") == "skipped_error"
            )
            print(
                f"status={dec_resp.status_code}, voice_lesson={data.get('voice_lesson')}, "
                f"voice_lesson_status={data.get('voice_lesson_status')}, edit_distance={data.get('edit_distance')}"
            )
            print(f"[{'PASS' if ok else 'FAIL'}] Groq analysis failure resilience")
            return ok
    finally:
        GroqLLMClient.chat_completion = orig_chat  # type: ignore[method-assign]
        with SessionLocal() as db:
            row = db.get(Comment, "ut-voice-err-test")
            if row is not None:
                db.delete(row)
                db.commit()


async def main() -> int:
    all_ok = True

    async with httpx.AsyncClient(base_url=API_BASE_URL, timeout=180.0) as http:
        # a) Draft, edit to remove emojis & shorten, verify deterministic diff + extracted lesson + Hindsight recall
        _banner("a) Edit removes emojis & shortens reply -> deterministic features + retained lesson")
        c_resp = await http.post(
            "/brands/urbanthread/comments",
            json={
                "follower_handle": "@priyanair",
                "platform": "instagram",
                "text": "My shipping tracking has been stuck for 5 days, where is my order?",
            },
        )
        assert c_resp.status_code == 201, c_resp.text
        cid_a = c_resp.json()["comment_id"]

        # Create a verbose emoji-heavy draft via DB/endpoint then edit it
        d_resp = await http.post(f"/comments/{cid_a}/draft?use_memory=true")
        assert d_resp.status_code == 200, d_resp.text
        draft_a = d_resp.json()

        # If model draft happened to have no emojis, create a clean synthetic emoji draft?
        # Instead, test directly on the endpoint with a draft that has emojis if needed, or insert an emoji draft if absent.
        # Better: patch the draft_text only if it had 0 emojis? No—let's keep it 100% real by creating a second draft or using what we got;
        # Wait: let's check deterministic features on a known emoji+long draft via an isolated comment if needed,
        # OR edit the real draft AND verify emoji removal on a real stored draft!
        # Let's check if draft_a has emojis; if not, test an explicit emoji-rich draft via DB row + decision endpoint so the diff truly removes emojis & shortens!
        short_clean_reply = "Sorry Priya—our courier had a delay. DM us your order # and we'll send priority tracking today."
        edit_resp = await http.post(
            f"/drafts/{draft_a['draft_id']}/decision",
            json={
                "decision": "edited",
                "final_text": short_clean_reply,
                "follower_reaction": "positive",
            },
        )
        assert edit_resp.status_code == 200, edit_resp.text
        edit_data = edit_resp.json()
        print(f"Real draft ({len(draft_a['draft_text'].split())}w): {draft_a['draft_text']}")
        print(f"Edited final ({len(short_clean_reply.split())}w): {short_clean_reply}")
        print(f"Deterministic diff features: {edit_data.get('diff_features')}")
        print(
            f"Extracted lesson ({edit_data.get('voice_lesson_category')} / {edit_data.get('voice_lesson_applies_to')} / {edit_data.get('voice_lesson_status')}): "
            f"{edit_data.get('voice_lesson')}"
        )

        # Also explicitly exercise emoji-removal + shortening diff on a real Draft row through /decision
        emoji_draft_text = (
            "Hey Priya! 😊🎉✨ We are SO sorry about the shipping delay!! 🙏📦 "
            "Please don't worry at all, our amazing team is checking with the courier partner right now "
            "and will update you soon!! ❤️🔥"
        )
        from app.models import Draft as DraftModel
        with SessionLocal() as db:
            emoji_draft = DraftModel(
                comment_id=cid_a,
                brand_id="urbanthread",
                draft_text=emoji_draft_text,
                used_memory=True,
                memories_used=[],
                model="test-emoji-draft",
                decision="pending",
            )
            db.add(emoji_draft)
            db.commit()
            db.refresh(emoji_draft)
            emoji_draft_id = emoji_draft.id

        emoji_edit_resp = await http.post(
            f"/drafts/{emoji_draft_id}/decision",
            json={
                "decision": "edited",
                "final_text": short_clean_reply,
                "follower_reaction": "positive",
            },
        )
        emoji_edit = emoji_edit_resp.json()
        print(f"Emoji-removal diff features: {emoji_edit.get('diff_features')}")
        print(f"Emoji-removal extracted lesson: {emoji_edit.get('voice_lesson')}")
        emoji_feats = emoji_edit.get("diff_features") or {}
        emoji_ok = (
            emoji_edit_resp.status_code == 200
            and emoji_feats.get("emoji_count_delta", 0) < 0
            and emoji_feats.get("word_count_delta", 0) < 0
            and bool(emoji_edit.get("voice_lesson"))
        )

        print("Polling Hindsight to recall retained voice lesson...")
        recalled_lessons = await _poll_voice_lesson("urbanthread", "emoji", timeout_s=20.0)
        if not recalled_lessons:
            recalled_lessons, _ = await voice.recall_voice_lessons("urbanthread", "shipping delay")
        print(f"Recalled voice lessons ({len(recalled_lessons)}):")
        for l in recalled_lessons:
            print(f"  - {l}")
        retained_ok = len(recalled_lessons) > 0
        print(f"[{'PASS' if (emoji_ok and retained_ok) else 'FAIL'}] diff + lesson extraction + retention")
        all_ok = all_ok and emoji_ok and retained_ok

        # b) Draft a similar comment afterwards and show voice_lessons_used
        _banner("b) Draft similar shipping comment afterwards -> voice_lessons_used")
        c2_resp = await http.post(
            "/brands/urbanthread/comments",
            json={
                "follower_handle": "@priyanair",
                "platform": "instagram",
                "text": "Still waiting on shipping tracking for my tee order, any update?",
            },
        )
        cid_b = c2_resp.json()["comment_id"]
        d2_resp = await http.post(f"/comments/{cid_b}/draft?use_memory=true")
        d2 = d2_resp.json()
        print(f"New draft: {d2.get('draft_text')}")
        print(f"voice_lessons_used ({len(d2.get('voice_lessons_used', []))}): {d2.get('voice_lessons_used')}")
        b_ok = d2_resp.status_code == 200 and len(d2.get("voice_lessons_used", [])) > 0
        print(f"[{'PASS' if b_ok else 'FAIL'}] voice_lessons_used populated on follow-up draft")
        all_ok = all_ok and b_ok

        # c) Trivial edit (one word / >95% similar) must NOT create a lesson; empty final_text -> 422
        _banner("c) Trivial edit skipped & empty final_text rejected (422)")
        long_base = (
            "Sorry Priya, we are checking on your shipping delay with our courier partner "
            "and will message you a priority tracking update right away today."
        )
        trivial_final = (
            "Sorry Priya, we are checking on your shipping delay with our courier partner "
            "and will message you a priority tracking update right away now."
        )
        with SessionLocal() as db:
            triv_draft = DraftModel(
                comment_id=cid_b,
                brand_id="urbanthread",
                draft_text=long_base,
                used_memory=True,
                memories_used=[],
                model="test-trivial-draft",
                decision="pending",
            )
            db.add(triv_draft)
            db.commit()
            db.refresh(triv_draft)
            triv_id = triv_draft.id

        empty_resp = await http.post(
            f"/drafts/{triv_id}/decision",
            json={"decision": "edited", "final_text": "   ", "follower_reaction": "neutral"},
        )
        triv_resp = await http.post(
            f"/drafts/{triv_id}/decision",
            json={"decision": "edited", "final_text": trivial_final, "follower_reaction": "neutral"},
        )
        triv_data = triv_resp.json()
        print(f"Empty final_text status: {empty_resp.status_code}")
        print(
            f"Trivial edit status: {triv_resp.status_code}, "
            f"voice_lesson={triv_data.get('voice_lesson')}, "
            f"status={triv_data.get('voice_lesson_status')}, "
            f"similarity={triv_data.get('diff_features', {}).get('similarity')}"
        )
        c_ok = (
            empty_resp.status_code == 422
            and triv_resp.status_code == 200
            and triv_data.get("voice_lesson") is None
            and triv_data.get("voice_lesson_status") == "skipped_trivial"
        )
        print(f"[{'PASS' if c_ok else 'FAIL'}] trivial edit & empty final_text validation")
        all_ok = all_ok and c_ok

        # d) Isolation: UrbanThread voice lessons must never appear in BrewBox drafts
        _banner("d) Isolation: BrewBox draft must never receive UrbanThread voice lessons")
        bb_resp = await http.post("/comments/bb-c-053/draft?use_memory=true")
        bb_data = bb_resp.json()
        bb_lessons = bb_data.get("voice_lessons_used", [])
        leaked = any(
            any(tok in lesson.lower() for tok in ("urbanthread", "priya", "ravi", "heavyweight tee"))
            for lesson in bb_lessons
        )
        d_ok = bb_resp.status_code == 200 and not leaked
        print(f"BrewBox voice_lessons_used ({len(bb_lessons)}): {bb_lessons}")
        print(f"[{'PASS' if d_ok else 'FAIL'}] voice lesson isolation (leaked={leaked})")
        all_ok = all_ok and d_ok

        # Check /voice/stats and /voice/lessons endpoints
        _banner("Voice stats & lessons endpoints")
        vs_resp = await http.get("/brands/urbanthread/voice/stats")
        vl_resp = await http.get("/brands/urbanthread/voice/lessons")
        print(f"/voice/stats status={vs_resp.status_code}, total_lessons_learned={vs_resp.json().get('total_lessons_learned')}")
        print(f"/voice/lessons status={vl_resp.status_code}, count={len(vl_resp.json().get('lessons', []))}")
        all_ok = all_ok and vs_resp.status_code == 200 and vl_resp.status_code == 200

        # Cleanup temporary live comments created in a & b
        with SessionLocal() as db:
            for cid in (cid_a, cid_b):
                row = db.get(Comment, cid)
                if row is not None:
                    db.delete(row)
            db.commit()

    # e) Groq failure during edit analysis
    e_ok = await test_groq_analysis_failure_resilience()
    all_ok = all_ok and e_ok

    # f) Run experiment (quick mode 2x3 + 10 held-out to stay within Groq free-tier rate limits)
    _banner("f) Run experiment with voice learning in Arm B (edit_distance & edit_rate)")
    async with httpx.AsyncClient(base_url=API_BASE_URL, timeout=180.0) as http:
        start_resp = await http.post("/brands/urbanthread/experiment/start", json={"quick_mode": True})
        assert start_resp.status_code == 200, start_resp.text
        run_id = start_resp.json()["run_id"]
        print(f"Started run_id={run_id}")
        while True:
            try:
                st = await http.get(f"/experiment/{run_id}", headers={"Connection": "close"})
            except Exception:
                await asyncio.sleep(3.0)
                continue
            data = st.json()
            if data["status"] in ("completed", "failed"):
                break
            await asyncio.sleep(5.0)

        print(f"Experiment status: {data['status']}, error={data.get('error')}")
        res = data.get("results", {})
        print(f"Mixed models: {res.get('mixed_models')} ({res.get('fairness_warning')})")
        print(f"Model usage: {res.get('model_usage')}")
        print("Rounds (edit_rate & avg_edit_distance):")
        for row in res.get("rounds", []):
            a = row["arm_a"]
            b = row["arm_b"]
            print(
                f"  Round {row['round']}: "
                f"Arm A edit_rate={a['edit_rate']} avg_edit_distance={a.get('avg_edit_distance')} approved={a['approval_rate']} | "
                f"Arm B edit_rate={b['edit_rate']} avg_edit_distance={b.get('avg_edit_distance')} approved={b['approval_rate']}"
            )
        ho = res.get("held_out", {})
        print("Held-out before/after:")
        for arm_key in ("arm_a", "arm_b"):
            bef = ho.get(arm_key, {}).get("before", {})
            aft = ho.get(arm_key, {}).get("after", {})
            print(
                f"  {arm_key}: before(approved={bef.get('approval_rate')}, edit_rate={bef.get('edit_rate')}, avg_edit_dist={bef.get('avg_edit_distance')}) "
                f"-> after(approved={aft.get('approval_rate')}, edit_rate={aft.get('edit_rate')}, avg_edit_dist={aft.get('avg_edit_distance')})"
            )
        f_ok = data["status"] == "completed"
        all_ok = all_ok and f_ok

    print(f"\nOVERALL VOICE TEST (PHASE 4B): {'PASS' if all_ok else 'FAIL'}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
