"""Phase 2 end-to-end verification script for PulseMind backend."""

import asyncio
import os
import sys
import time
from pathlib import Path

import httpx

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app import memory  # noqa: E402
from app.config import get_settings  # noqa: E402
from app.db import SessionLocal, init_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Comment  # noqa: E402
from app.seed_data import seed_synthetic_data  # noqa: E402

API_BASE_URL = os.getenv("PULSEMIND_API_URL", "http://127.0.0.1:8000").rstrip("/")


def _banner(title: str) -> None:
    print(f"\n=== {title} ===")


async def _poll_recall(brand_id: str, query: str, needle: str, timeout_s: float = 20.0) -> list[dict]:
    """Poll Hindsight recall briefly so background consolidation finishes after retain."""
    deadline = time.monotonic() + timeout_s
    last_results: list[dict] = []
    while time.monotonic() < deadline:
        try:
            last_results = await memory.recall(brand_id=brand_id, query=query)
            if any(needle.lower() in (r.get("text") or "").lower() for r in last_results):
                return last_results
        except memory.MemoryError:
            pass
        await asyncio.sleep(2.0)
    return last_results


async def test_hindsight_failure_fallback() -> bool:
    """Simulate Hindsight outage via unreachable URL and confirm graceful draft fallback."""
    _banner("e) Simulate Hindsight failure & graceful fallback")
    settings = get_settings()
    original_url = settings.hindsight_base_url
    await memory.close_hindsight_client()
    settings.hindsight_base_url = "http://127.0.0.1:59999"

    try:
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(transport=transport, base_url="http://testserver", timeout=60.0) as local_http:
            resp = await local_http.post("/comments/ut-c-053/draft?use_memory=true")
            data = resp.json()
            ok = (
                resp.status_code == 200
                and bool(data.get("draft_text"))
                and data.get("memory_unavailable") is True
                and data.get("used_memory") is False
                and data.get("memories_used") == []
            )
            print(f"[{'PASS' if ok else 'FAIL'}] graceful fallback status={resp.status_code} "
                  f"memory_unavailable={data.get('memory_unavailable')} "
                  f"used_memory={data.get('used_memory')} "
                  f"draft={data.get('draft_text')!r}")
            return ok
    finally:
        await memory.close_hindsight_client()
        settings.hindsight_base_url = original_url


async def main() -> int:
    all_ok = True

    # a) Seed SQLite & backfill UrbanThread and BrewBox into Hindsight
    _banner("a) Seed SQLite & backfill UrbanThread + BrewBox")
    init_db()
    with SessionLocal() as db:
        seed_summary = seed_synthetic_data(db)
    print(f"Seed summary: {seed_summary}")

    async with httpx.AsyncClient(base_url=API_BASE_URL, timeout=180.0) as http:
        for brand_id in ("urbanthread", "brewbox"):
            resp = await http.post(f"/brands/{brand_id}/memory/backfill")
            print(f"Backfill {brand_id}: status={resp.status_code}, body={resp.json()}")
            if resp.status_code != 200:
                print(f"[FAIL] Backfill failed for {brand_id}")
                return 1

        print("Waiting for Hindsight background consolidation...")
        polled = await _poll_recall("urbanthread", "Ravi size M", "Ravi")
        print(f"Poll check (urbanthread Ravi): {len(polled)} recalled items")

        # b) Ravi's new comment: compare without memory vs with memory
        _banner("b) Ravi's new comment (ut-c-051): compare without vs with memory")
        cmp_resp = await http.post("/comments/ut-c-051/compare")
        if cmp_resp.status_code != 200:
            print(f"[FAIL] compare failed: {cmp_resp.status_code} {cmp_resp.text}")
            return 1
        cmp_data = cmp_resp.json()
        print(f"Comment: {cmp_data['comment_text']}")
        print(f"Without memory: {cmp_data['without_memory']['draft_text']}")
        print(f"With memory:    {cmp_data['with_memory']['draft_text']}")
        print(f"Memories used ({len(cmp_data['memories_used'])}):")
        for item in cmp_data["memories_used"]:
            print(f"  - {item.get('text')}")

        # c) Approve one, reject one with negative reaction, then draft similar comment
        _banner("c) Self-evaluation loop: approve one, reject one w/ negative reaction")
        ravi_draft_id = cmp_data["with_memory"]["draft_id"]
        approve_resp = await http.post(
            f"/drafts/{ravi_draft_id}/decision",
            json={"decision": "approved", "follower_reaction": "positive"},
        )
        print(f"Approve decision: status={approve_resp.status_code}, body={approve_resp.json()}")
        all_ok = all_ok and approve_resp.status_code == 200

        priya_draft_resp = await http.post("/comments/ut-c-052/draft?use_memory=true")
        priya_draft = priya_draft_resp.json()
        print(f"Draft for ut-c-052 (Priya sizing): {priya_draft.get('draft_text')}")

        reject_resp = await http.post(
            f"/drafts/{priya_draft['draft_id']}/decision",
            json={
                "decision": "rejected",
                "final_text": "Sorry Priya—our M batch ran snug! DM us your order # and we'll ship a free L exchange.",
                "follower_reaction": "negative",
            },
        )
        print(f"Reject decision: status={reject_resp.status_code}, body={reject_resp.json()}")
        all_ok = all_ok and reject_resp.status_code == 200

        print("Polling Hindsight until rejected failure memory is indexed...")
        failure_recalled = await _poll_recall(
            "urbanthread",
            "Priya Nair Cobalt Tee size M failure rejected",
            "FAILURE TO AVOID",
        )
        print(f"Polled failure recall count: {len(failure_recalled)}")

        # Draft a similar sizing comment (re-drafting ut-c-052 or ut-c-059) and check memories_used
        follow_resp = await http.post("/comments/ut-c-052/draft?use_memory=true")
        follow_data = follow_resp.json()
        mems = follow_data.get("memories_used", [])
        includes_failure = any(
            "failure to avoid" in (m.get("text") or "").lower()
            or "rejected" in (m.get("text") or "").lower()
            or "cobalt tee" in (m.get("text") or "").lower()
            for m in mems
        )
        print(f"Follow-up draft: {follow_data.get('draft_text')}")
        print(f"Recalled memories include failure: {includes_failure} ({len(mems)} items)")
        for m in mems:
            print(f"  - {m.get('text')}")
        print(f"[{'PASS' if includes_failure else 'FAIL'}] failure learning recall")
        all_ok = all_ok and includes_failure

        # d) Isolation: BrewBox must never recall UrbanThread data
        _banner("d) Isolation: BrewBox draft must never recall UrbanThread data")
        bb_resp = await http.post("/comments/bb-c-051/draft?use_memory=true")
        bb_data = bb_resp.json()
        bb_texts = " ".join((m.get("text") or "") for m in bb_data.get("memories_used", [])).lower()
        leaked = any(term in bb_texts for term in ("urbanthread", "ravi", "heavyweight tee", "sand crewneck", "cobalt tee"))
        iso_ok = bb_resp.status_code == 200 and not leaked
        print(f"BrewBox draft: {bb_data.get('draft_text')}")
        print(f"BrewBox memories_used ({len(bb_data.get('memories_used', []))}):")
        for m in bb_data.get("memories_used", []):
            print(f"  - {m.get('text')}")
        print(f"[{'PASS' if iso_ok else 'FAIL'}] isolation (leaked={leaked})")
        all_ok = all_ok and iso_ok

        # Check ledger stats & inbox & input validation
        _banner("Ledger stats, inbox & input validation")
        stats_resp = await http.get("/brands/urbanthread/ledger/stats")
        inbox_resp = await http.get("/brands/urbanthread/inbox")
        missing_resp = await http.post("/comments/does-not-exist/draft?use_memory=true")
        with SessionLocal() as db:
            db.add(Comment(id="ut-empty-test", brand_id="urbanthread", follower_id="ut-ravi", platform="x", text="   ", status="new"))
            db.add(Comment(id="ut-long-test", brand_id="urbanthread", follower_id="ut-ravi", platform="x", text="x" * 2005, status="new"))
            db.commit()
        try:
            empty_resp = await http.post("/comments/ut-empty-test/draft?use_memory=false")
            long_resp = await http.post("/comments/ut-long-test/draft?use_memory=false")
        finally:
            with SessionLocal() as db:
                for cid in ("ut-empty-test", "ut-long-test"):
                    row = db.get(Comment, cid)
                    if row is not None:
                        db.delete(row)
                        db.commit()

        print(f"Ledger stats: status={stats_resp.status_code}, body={stats_resp.json()}")
        print(f"Inbox total_comments={inbox_resp.json().get('total_comments')}")
        val_ok = (
            missing_resp.status_code == 404
            and empty_resp.status_code == 422
            and long_resp.status_code == 422
        )
        print(
            f"[{'PASS' if val_ok else 'FAIL'}] validation "
            f"(unknown=404:{missing_resp.status_code}, empty=422:{empty_resp.status_code}, too_long=422:{long_resp.status_code})"
        )
        all_ok = all_ok and stats_resp.status_code == 200 and inbox_resp.status_code == 200 and val_ok

    # e) Simulate Hindsight failure
    fallback_ok = await test_hindsight_failure_fallback()
    all_ok = all_ok and fallback_ok

    print(f"\nOVERALL PHASE 2 TEST: {'PASS' if all_ok else 'FAIL'}")
    return 0 if all_ok else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
