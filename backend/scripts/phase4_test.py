"""Phase 4 verification script: demo-reset, tightened JSON reply+why, and full A/B experiment."""

import json
import os
import sys
import time
from pathlib import Path

import httpx

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

API_BASE_URL = os.getenv("PULSEMIND_API_URL", "http://127.0.0.1:8000").rstrip("/")


def main() -> int:
    with httpx.Client(base_url=API_BASE_URL, timeout=180.0) as http:
        print("=== 1. Demo Reset confirmation & execution ===")
        bad_reset = http.post("/dev/demo-reset", json={"confirm": False})
        print(f"confirm=False status={bad_reset.status_code} body={bad_reset.json()}")
        if bad_reset.status_code != 400:
            print("[FAIL] Expected 400 when confirm=false")
            return 1

        good_reset = http.post("/dev/demo-reset", json={"confirm": True})
        print(f"confirm=True status={good_reset.status_code} body={good_reset.json()}")
        if good_reset.status_code != 200:
            print("[FAIL] Demo reset failed")
            return 1

        print("\n=== 2. Tightened JSON draft + why + memory_refs ===")
        time.sleep(4.0)
        cmp_resp = http.post("/comments/ut-c-051/compare")
        if cmp_resp.status_code != 200:
            print(f"[FAIL] compare failed: {cmp_resp.status_code} {cmp_resp.text}")
            return 1
        cmp = cmp_resp.json()
        wm = cmp["with_memory"]
        print(f"With-memory reply: {wm['draft_text']}")
        print(f"Why:               {wm['why']}")
        print(f"memory_refs:       {wm['memory_refs']}")
        print(f"referenced_mems:   {wm['referenced_memories']}")

        print("\n=== 3. Start full 6x5 A/B experiment (Arm A vs Arm B + 10 held-out) ===")
        start_resp = http.post("/brands/urbanthread/experiment/start", json={})
        if start_resp.status_code != 200:
            print(f"[FAIL] start failed: {start_resp.status_code} {start_resp.text}")
            return 1
        start_data = start_resp.json()
        run_id = start_data["run_id"]
        print(f"Started run_id={run_id}, total_steps={start_data['progress_total']}")

        last_progress = -1
        while True:
            try:
                st_resp = http.get(f"/experiment/{run_id}", headers={"Connection": "close"})
                st = st_resp.json()
            except httpx.TransportError as exc:
                print(f"  [poll retry] {exc}")
                time.sleep(3.0)
                continue
            prog = st["progress_current"]
            if prog != last_progress or st["status"] in ("completed", "failed"):
                print(
                    f"  status={st['status']} round={st['current_round']}/{st['rounds_configured']} "
                    f"progress={prog}/{st['progress_total']}"
                )
                last_progress = prog
            if st["status"] in ("completed", "failed"):
                break
            time.sleep(3.0)

        if st["status"] != "completed":
            print(f"[FAIL] Experiment failed: {st.get('error')}")
            return 1

        res = st["results"]
        print(f"\nLabel:           {res.get('label')}")
        print(f"Arm B bank:      {res.get('arm_b_bank_id')}")
        print(f"Total runtime:   {res.get('runtime_seconds')}s")
        print(f"Rate limit hits: {res.get('rate_limit_hits')}")

        print("\nRounds table:")
        for row in res.get("rounds", []):
            a = row["arm_a"]
            b = row["arm_b"]
            print(
                f"  Round {row['round']}: "
                f"Arm A approved={a['approved']}/{a['count']} ({a['approval_rate']*100:.1f}%) edited={a['edited']} rejected={a['rejected']} | "
                f"Arm B approved={b['approved']}/{b['count']} ({b['approval_rate']*100:.1f}%) edited={b['edited']} rejected={b['rejected']}"
            )

        ho = res.get("held_out", {})
        print("\nHeld-out (10 comments):")
        for arm_key in ("arm_a", "arm_b"):
            arm_ho = ho.get(arm_key, {})
            bef = arm_ho.get("before", {})
            aft = arm_ho.get("after", {})
            print(
                f"  {arm_key}: before={bef.get('approved')}/{bef.get('count')} ({bef.get('approval_rate', 0)*100:.1f}%) "
                f"-> after={aft.get('approved')}/{aft.get('count')} ({aft.get('approval_rate', 0)*100:.1f}%)"
            )

        print("\nArm B Example Drafts (Round 1 vs Round 6):")
        examples = res.get("arm_b_examples", {})
        for key in sorted(examples.keys()):
            ex = examples[key]
            print(f"  [{key}] comment={ex['comment_id']} ({ex['follower']}) decision={ex['decision']}")
            print(f"    draft:   {ex['draft_text']}")
            print(f"    why:     {ex['why']}")
            print(f"    refs:    {ex['memory_refs']} (recalled={ex['memories_recalled']})")
            print(f"    judge:   {ex['reason']}")

        print("\nCaveats:")
        for c in res.get("caveats", []):
            print(f"  - {c}")

        stats = http.get("/brands/urbanthread/ledger/stats").json()
        print(
            f"\nLedger stats separation: human_total={stats['human']['total_decisions']} "
            f"simulated_total={stats['simulated']['total_decisions']} "
            f"sim_arm_a={stats['simulated']['arm_a']['decided']} "
            f"sim_arm_b={stats['simulated']['arm_b']['decided']}"
        )

        # Save full JSON snapshot to scratch for reference
        print("\n[PASS] Phase 4 experiment verification complete.")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
