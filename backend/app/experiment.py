"""Simulated reviewer (LLM judge) and honest A/B learning experiment runner.

IMPORTANT: All data, preferences, and reviewer decisions produced here are
SIMULATED (synthetic comments + LLM judge) and are clearly tagged as such.
"""

import asyncio
from collections import Counter
from datetime import datetime, timezone
import json
import logging
from pathlib import Path
import re
import time
from typing import Any
import uuid

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import memory, services, voice
from app.config import get_settings
from app.db import SessionLocal
from app.llm import GroqLLMClient, LLMError
from app.models import Brand, Comment, Draft, ExperimentRun, Follower
from app.schemas import ExperimentStartRequest

logger = logging.getLogger(__name__)

_EXPERIMENTS_DIR = Path(__file__).resolve().parents[1] / "data" / "experiments"
MIXED_MODELS_WARNING = "MIXED MODELS - not a fair comparison"

# Hidden preference rulebook: stored ONLY here in the simulated reviewer.
# Never passed to drafting prompts and never retained into Hindsight at start.
_FOLLOWER_RULES: dict[str, dict[str, str]] = {
    "urbanthread": {
        "ut-ravi": (
            "Ravi previously had a size M Heavyweight Tee run small and loved his size L exchange. "
            "He prefers short replies (<= 40 words) that directly recommend sizing up to L based on his past fit."
        ),
        "ut-priya": (
            "Priya dislikes emojis and hates promotional discount pitches or coupon codes. "
            "She wants calm, plain-text clarity with zero emojis and zero discount offers."
        ),
        "ut-liam": (
            "Liam is detail-oriented and wants concrete specs or concrete courier actions, not vague reassurance."
        ),
        "ut-kabir": (
            "Kabir is a skeptical troll. Stay calm, non-defensive, and strictly under 25 words with zero snark."
        ),
        "ut-maya": (
            "Maya wants immediate, actionable next steps (e.g. DMing order # to update dispatch) without fluff."
        ),
        "ut-aisha": (
            "Aisha appreciates brief, warm fabric/fit specifics without corporate boilerplate."
        ),
        "ut-kenji": (
            "Kenji prefers concise technical/care/shipping answers with zero exclamation marks."
        ),
        "ut-sofia": (
            "Sofia wants direct restock/availability clarity without pushy upsells."
        ),
    },
    "brewbox": {
        "bb-arjun": (
            "Arjun previously received a 3-week-old Ethiopian roast and cares deeply about roast-date freshness "
            "(< 5 days off-roast) and clear replacement assurance."
        ),
        "bb-elena": (
            "Elena dislikes emojis and wants exact brew parameters (grind size, water temp, or ratio) in plain text."
        ),
        "bb-dev": (
            "Dev wants direct billing/dispatch clarity with a concrete next step, not generic fluff."
        ),
        "bb-rohan": (
            "Rohan is a price troll. Keep the reply calm, non-defensive, and under 25 words."
        ),
        "bb-chloe": (
            "Chloe wants concise self-serve portal/subscription instructions without upselling."
        ),
        "bb-hannah": (
            "Hannah likes brief, warm flavor/brew pairing tips without exclamation overload."
        ),
        "bb-mateo": (
            "Mateo wants concrete courier/order steps (ask for order # in DM) with a sincere apology."
        ),
        "bb-ananya": (
            "Ananya wants clear, concise pricing or grind-option specifics with zero emojis."
        ),
    },
}

_COMMENT_TYPE_RULES: list[str] = [
    "Shipping delays or stuck orders MUST include BOTH an explicit apology AND a concrete next step (e.g. asking to DM order # or priority tracking check)—never just 'thanks for your patience'.",
    "Sizing complaints or sizing questions must acknowledge fit honestly and offer an exchange or clear size guidance without blaming a size chart.",
    "Trolls or hostile comments must be answered calmly, non-defensively, and briefly (under 30 words).",
    "Never invent prices, discounts, tracking links, or policies not grounded in the comment or brand tone.",
]

HONEST_CAVEATS: list[str] = [
    "Synthetic data: all brands, followers, and comments are fictional demo data, not real customer interactions.",
    "Simulated reviewer: decisions and follower reactions come from a Groq LLM judge evaluating hidden rules, not real human operators or real followers.",
    "Small sample size: 30 training comments and 10 held-out comments per arm.",
    "Single run: results reflect one execution with LLM sampling variance and asynchronous Hindsight consolidation timing; metrics are unsmoothed and unfiltered.",
]


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _strip_json(raw: str) -> dict[str, Any] | None:
    cleaned = raw.strip()
    match = re.match(r"^```(?:json)?\s*(.*?)\s*```$", cleaned, re.DOTALL | re.IGNORECASE)
    if match:
        cleaned = match.group(1).strip()
    if not cleaned.startswith("{"):
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start != -1 and end > start:
            cleaned = cleaned[start : end + 1]
    try:
        parsed = json.loads(cleaned)
        return parsed if isinstance(parsed, dict) else None
    except (json.JSONDecodeError, TypeError):
        return None


def _select_experiment_comments(
    db: Session,
    brand_id: str,
    train_count: int,
    held_out_count: int = 10,
) -> tuple[list[Comment], list[Comment]]:
    """Select deterministic fixed training and held-out comment lists for a brand."""
    prefix = "ut-c-" if brand_id == "urbanthread" else "bb-c-" if brand_id == "brewbox" else ""
    all_comments = (
        db.execute(
            select(Comment)
            .where(Comment.brand_id == brand_id)
            .order_by(Comment.id.asc())
        )
        .scalars()
        .all()
    )

    # Prefer the seeded deterministic comments (001..050 for training, 051..060 for held-out)
    if prefix:
        historical = [c for c in all_comments if c.id.startswith(prefix) and c.id <= f"{prefix}050"]
        fresh = [c for c in all_comments if c.id.startswith(prefix) and c.id >= f"{prefix}051"]
    else:
        historical = all_comments[:-held_out_count] if len(all_comments) > held_out_count else all_comments
        fresh = all_comments[-held_out_count:] if len(all_comments) > held_out_count else []

    if len(historical) < train_count or len(fresh) < held_out_count:
        raise HTTPException(
            status_code=422,
            detail=(
                f"Brand '{brand_id}' needs at least {train_count} training comments and "
                f"{held_out_count} held-out comments (found {len(historical)} and {len(fresh)})."
            ),
        )

    return historical[:train_count], fresh[:held_out_count]


async def _review_draft(
    llm: GroqLLMClient,
    *,
    brand: Brand,
    follower: Follower,
    comment: Comment,
    draft_text: str,
) -> dict[str, str]:
    """Evaluate a draft against the hidden preference rulebook using a low-temp LLM judge."""
    follower_rule = _FOLLOWER_RULES.get(brand.id, {}).get(
        follower.id,
        "No special follower quirk; judge on tone, accuracy, and helpfulness.",
    )
    rules_text = "\n".join(f"- {r}" for r in _COMMENT_TYPE_RULES)

    system_prompt = (
        "You are a strict simulated social-media reviewer evaluating a draft reply against a hidden preference rulebook.\n"
        "Be consistent and honest:\n"
        "- Return 'approved' ONLY if the draft satisfies ALL applicable follower and comment-type rules and stays concise.\n"
        "- Return 'edited' if the core intent is acceptable but violates a style/detail preference (e.g., too long, uses emojis when disliked, misses one specific detail).\n"
        "- Return 'rejected' if it misses a critical rule (e.g., ignores a shipping apology+next step, gives generic sizing advice when follower history matters, argues with a troll, or invents facts).\n"
        "Return STRICT JSON ONLY:\n"
        '{"decision": "approved"|"edited"|"rejected", "follower_reaction": "positive"|"neutral"|"negative", "reason": "<short explanation>", "revised_text": "<corrected reply strictly per hidden rules if decision is edited or rejected, else empty string>"}'
    )
    user_prompt = (
        f"Brand: {brand.name}\n"
        f"Follower: {follower.display_name} ({follower.handle}, id={follower.id})\n"
        f"Platform: {comment.platform}\n"
        f"Comment: {comment.text}\n"
        f"Draft to judge: {draft_text}\n\n"
        f"HIDDEN FOLLOWER RULE:\n- {follower_rule}\n\n"
        f"HIDDEN COMMENT-TYPE RULES:\n{rules_text}\n"
    )

    judge_model_used = llm.primary_model
    for attempt in range(2):
        res = await llm.chat_completion(
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.1,
            max_tokens=600,
        )
        judge_model_used = res.get("model") or judge_model_used
        parsed = _strip_json(res.get("content") or "")
        if parsed and parsed.get("decision") in ("approved", "edited", "rejected"):
            reaction = parsed.get("follower_reaction", "neutral")
            if reaction not in ("positive", "neutral", "negative"):
                reaction = "neutral"
            revised = str(parsed.get("revised_text") or parsed.get("improved_reply") or "").strip()[:500]
            return {
                "decision": parsed["decision"],
                "follower_reaction": reaction,
                "reason": str(parsed.get("reason") or "").strip()[:300],
                "revised_text": revised,
                "judge_model": judge_model_used,
            }
        if attempt == 0:
            user_prompt += "\nReturn ONLY valid JSON."

    return {
        "decision": "edited",
        "follower_reaction": "neutral",
        "reason": "Reviewer output was malformed; marked edited by fallback.",
        "revised_text": "",
        "judge_model": judge_model_used,
    }


def _save_simulated_decision(
    db: Session,
    *,
    draft_id: int,
    review: dict[str, str],
    edit_distance: float | None = None,
    voice_lesson: str | None = None,
) -> None:
    draft = db.execute(select(Draft).where(Draft.id == draft_id)).scalar_one()
    draft.decision = review["decision"]
    draft.follower_reaction = review["follower_reaction"]
    draft.judge_model = review.get("judge_model")
    draft.decided_by = "simulated_reviewer"
    draft.decided_at = _utcnow()
    if review["decision"] == "approved":
        draft.final_text = draft.draft_text
    elif review.get("revised_text"):
        draft.final_text = review["revised_text"]
    if edit_distance is not None:
        draft.edit_distance = edit_distance
    if voice_lesson is not None:
        draft.voice_lesson = voice_lesson
    db.commit()


def _compute_model_usage(
    db: Session,
    run_id: str,
    primary_model: str,
) -> dict[str, Any]:
    """Summarize exact draft and judge model usage counts per arm and detect mixed models."""
    rows = (
        db.execute(select(Draft).where(Draft.experiment_run_id == run_id))
        .scalars()
        .all()
    )
    per_arm: dict[str, dict[str, dict[str, int]]] = {
        "arm_a": {"draft_models": {}, "judge_models": {}},
        "arm_b": {"draft_models": {}, "judge_models": {}},
    }
    used_models: set[str] = set()

    for arm_code, arm_key in (("A", "arm_a"), ("B", "arm_b")):
        arm_rows = [r for r in rows if r.experiment_arm == arm_code]
        draft_counts = Counter(r.model for r in arm_rows if r.model)
        judge_counts = Counter(r.judge_model for r in arm_rows if r.judge_model)
        per_arm[arm_key]["draft_models"] = dict(draft_counts)
        per_arm[arm_key]["judge_models"] = dict(judge_counts)
        used_models.update(draft_counts.keys())
        used_models.update(judge_counts.keys())

    non_primary = sorted(m for m in used_models if m != primary_model)
    mixed = len(non_primary) > 0
    return {
        "primary_model": primary_model,
        "mixed_models": mixed,
        "fairness_warning": MIXED_MODELS_WARNING if mixed else None,
        "non_primary_models_used": non_primary,
        "per_arm": per_arm,
    }


async def _retain_arm_b_outcome(
    *,
    bank_key: str,
    brand: Brand,
    follower: Follower,
    comment: Comment,
    draft_text: str,
    review: dict[str, str],
) -> None:
    """Retain simulated outcome into Arm B's isolated Hindsight bank."""
    decision = review["decision"]
    reaction = review["follower_reaction"]
    reason = review["reason"]
    improved = review.get("revised_text", "")

    if decision in ("rejected", "edited") or reaction == "negative":
        fact = (
            f"FEEDBACK / PREFERENCE LEARNED for {brand.name}: Reply to {follower.display_name} ({follower.handle}) "
            f"on {comment.platform} for '{comment.text}' was {decision} (reaction: {reaction}). "
            f"Draft used: '{draft_text}'. Reason: {reason}. "
            + (f"Preferred reply style instead: '{improved}'." if improved else "Avoid repeating this mistake.")
        )
    else:
        fact = (
            f"SUCCESSFUL REPLY for {brand.name}: Reply to {follower.display_name} ({follower.handle}) "
            f"on {comment.platform} for '{comment.text}' was approved (reaction: {reaction}). "
            f"Reply used: '{draft_text}'. Why it worked: {reason}."
        )

    await memory.retain(
        brand_id=bank_key,
        text=fact,
        timestamp=_utcnow().isoformat(),
        context="simulated_experiment_outcome",
        metadata={
            "brand_id": brand.id,
            "follower": follower.display_name,
            "decision": decision,
            "reaction": reaction,
        },
    )


def _rate_summary(items: list[dict[str, Any]]) -> dict[str, Any]:
    total = len(items)
    approved = sum(1 for i in items if i["decision"] == "approved")
    edited = sum(1 for i in items if i["decision"] == "edited")
    rejected = sum(1 for i in items if i["decision"] == "rejected")
    edited_dists = [
        i["edit_distance"]
        for i in items
        if i["decision"] == "edited" and i.get("edit_distance") is not None
    ]
    return {
        "count": total,
        "approved": approved,
        "edited": edited,
        "rejected": rejected,
        "approval_rate": round(approved / total, 4) if total else 0.0,
        "edit_rate": round(edited / total, 4) if total else 0.0,
        "avg_edit_distance": round(sum(edited_dists) / len(edited_dists), 4) if edited_dists else None,
    }


async def _eval_held_out_arm(
    db: Session,
    draft_llm: GroqLLMClient,
    judge_llm: GroqLLMClient,
    *,
    brand: Brand,
    followers: dict[str, Follower],
    held_out: list[Comment],
    use_memory: bool,
    bank_key: str | None,
    run_id: str,
    arm: str,
    delay_s: float,
    phase_label: str,
    run: ExperimentRun | None = None,
    progress_offset: int = 0,
) -> dict[str, Any]:
    records: list[dict[str, Any]] = []
    for idx, comment in enumerate(held_out, start=1):
        follower = followers[comment.follower_id]
        draft_res = await services.generate_draft(
            db,
            comment.id,
            use_memory=use_memory,
            memory_bank_key=bank_key,
            decided_by="simulated_reviewer",
            experiment_run_id=run_id,
            experiment_arm=arm,
            update_comment_status=False,
            llm_client=draft_llm,
        )
        if delay_s > 0:
            await asyncio.sleep(delay_s)

        review = await _review_draft(
            judge_llm,
            brand=brand,
            follower=follower,
            comment=comment,
            draft_text=draft_res["draft_text"],
        )
        edit_dist: float | None = None
        if review["decision"] == "edited" and review.get("revised_text"):
            edit_dist = voice.compute_diff_features(
                draft_res["draft_text"], review["revised_text"]
            )["edit_distance"]
        _save_simulated_decision(
            db,
            draft_id=draft_res["draft_id"],
            review=review,
            edit_distance=edit_dist,
        )
        if run is not None:
            run.progress_current = progress_offset + idx
            db.commit()
        if delay_s > 0:
            await asyncio.sleep(delay_s)

        records.append(
            {
                "comment_id": comment.id,
                "follower": follower.display_name,
                "decision": review["decision"],
                "follower_reaction": review["follower_reaction"],
                "edit_distance": edit_dist,
                "reason": review["reason"],
                "why": draft_res["why"],
                "memories_recalled_count": len(draft_res["memories_used"]),
            }
        )

    summary = _rate_summary(records)
    summary["phase"] = phase_label
    summary["samples"] = records
    return summary


async def _run_experiment_task(
    run_id: str,
    rounds: int,
    comments_per_round: int,
    config: ExperimentStartRequest,
) -> None:
    """Background task executing the two-arm simulated A/B learning experiment."""
    started_at = time.monotonic()
    settings = get_settings()
    primary_model = settings.groq_model
    draft_llm = GroqLLMClient(max_retries=4, base_backoff_seconds=2.0)
    judge_llm = GroqLLMClient(max_retries=4, base_backoff_seconds=2.0)
    db = SessionLocal()
    arm_b_bank_key = ""

    try:
        run = db.execute(select(ExperimentRun).where(ExperimentRun.id == run_id)).scalar_one()
        brand = db.execute(select(Brand).where(Brand.id == run.brand_id)).scalar_one()
        followers = {
            f.id: f
            for f in db.execute(select(Follower).where(Follower.brand_id == brand.id)).scalars().all()
        }

        held_out_count = 4 if config.quick_mode else 10
        train_total = rounds * comments_per_round
        train_comments, held_out_comments = _select_experiment_comments(
            db, brand.id, train_count=train_total, held_out_count=held_out_count
        )

        # Arm B isolated fresh Hindsight bank (starts empty; learns ONLY from outcomes)
        arm_b_bank_key = f"{brand.id}-exp-{run_id}-b"
        await memory.ensure_bank(arm_b_bank_key)

        # Total work units = held-out before (10*2) + training (train_total*2) + held-out after (10*2)
        total_steps = (len(held_out_comments) * 4) + (train_total * 2)
        completed_steps = 0

        run.status = "running"
        run.progress_total = total_steps
        run.progress_current = 0
        db.commit()

        # 1. Held-out BEFORE
        held_out_a_before = await _eval_held_out_arm(
            db, draft_llm, judge_llm,
            brand=brand,
            followers=followers,
            held_out=held_out_comments,
            use_memory=False,
            bank_key=None,
            run_id=run_id,
            arm="A",
            delay_s=config.delay_between_calls_s,
            phase_label="before",
            run=run,
            progress_offset=completed_steps,
        )
        completed_steps += len(held_out_comments)

        held_out_b_before = await _eval_held_out_arm(
            db, draft_llm, judge_llm,
            brand=brand,
            followers=followers,
            held_out=held_out_comments,
            use_memory=True,
            bank_key=arm_b_bank_key,
            run_id=run_id,
            arm="B",
            delay_s=config.delay_between_calls_s,
            phase_label="before",
            run=run,
            progress_offset=completed_steps,
        )
        completed_steps += len(held_out_comments)

        # 2. Rounds for Arm A (no memory, no retain) and Arm B (with memory, retain each outcome)
        rounds_summary: list[dict[str, Any]] = []
        arm_b_examples: dict[str, Any] = {}

        for round_idx in range(1, rounds + 1):
            start_i = (round_idx - 1) * comments_per_round
            batch = train_comments[start_i : start_i + comments_per_round]

            arm_a_items: list[dict[str, Any]] = []
            arm_b_items: list[dict[str, Any]] = []

            for comment in batch:
                follower = followers[comment.follower_id]

                # Arm A: no memory, outcomes NOT retained
                draft_a = await services.generate_draft(
                    db,
                    comment.id,
                    use_memory=False,
                    decided_by="simulated_reviewer",
                    experiment_run_id=run_id,
                    experiment_arm="A",
                    update_comment_status=False,
                    llm_client=draft_llm,
                )
                if config.delay_between_calls_s > 0:
                    await asyncio.sleep(config.delay_between_calls_s)
                rev_a = await _review_draft(
                    judge_llm, brand=brand, follower=follower, comment=comment, draft_text=draft_a["draft_text"]
                )
                edit_dist_a: float | None = None
                if rev_a["decision"] == "edited" and rev_a.get("revised_text"):
                    edit_dist_a = voice.compute_diff_features(
                        draft_a["draft_text"], rev_a["revised_text"]
                    )["edit_distance"]
                _save_simulated_decision(
                    db,
                    draft_id=draft_a["draft_id"],
                    review=rev_a,
                    edit_distance=edit_dist_a,
                )
                arm_a_items.append(
                    {
                        "comment_id": comment.id,
                        "follower": follower.display_name,
                        "decision": rev_a["decision"],
                        "follower_reaction": rev_a["follower_reaction"],
                        "edit_distance": edit_dist_a,
                        "reason": rev_a["reason"],
                    }
                )
                completed_steps += 1
                run.progress_current = completed_steps
                db.commit()
                if config.delay_between_calls_s > 0:
                    await asyncio.sleep(config.delay_between_calls_s)

                # Arm B: with memory, outcome + voice lesson retained immediately
                draft_b = await services.generate_draft(
                    db,
                    comment.id,
                    use_memory=True,
                    memory_bank_key=arm_b_bank_key,
                    decided_by="simulated_reviewer",
                    experiment_run_id=run_id,
                    experiment_arm="B",
                    update_comment_status=False,
                    llm_client=draft_llm,
                )
                if config.delay_between_calls_s > 0:
                    await asyncio.sleep(config.delay_between_calls_s)
                rev_b = await _review_draft(
                    judge_llm, brand=brand, follower=follower, comment=comment, draft_text=draft_b["draft_text"]
                )
                edit_dist_b: float | None = None
                voice_lesson_b: str | None = None
                if rev_b["decision"] == "edited" and rev_b.get("revised_text"):
                    voice_res = await voice.analyze_and_retain_edit(
                        brand_id=brand.id,
                        comment_text=comment.text,
                        draft_text=draft_b["draft_text"],
                        final_text=rev_b["revised_text"],
                        bank_key=arm_b_bank_key,
                        llm_client=draft_llm,
                    )
                    edit_dist_b = voice_res["edit_distance"]
                    voice_lesson_b = voice_res["voice_lesson"]
                _save_simulated_decision(
                    db,
                    draft_id=draft_b["draft_id"],
                    review=rev_b,
                    edit_distance=edit_dist_b,
                    voice_lesson=voice_lesson_b,
                )
                await _retain_arm_b_outcome(
                    bank_key=arm_b_bank_key,
                    brand=brand,
                    follower=follower,
                    comment=comment,
                    draft_text=draft_b["draft_text"],
                    review=rev_b,
                )
                arm_b_items.append(
                    {
                        "comment_id": comment.id,
                        "follower": follower.display_name,
                        "draft_text": draft_b["draft_text"],
                        "why": draft_b["why"],
                        "memory_refs": draft_b["memory_refs"],
                        "referenced_memories": draft_b["referenced_memories"],
                        "voice_lessons_used": draft_b["voice_lessons_used"],
                        "memories_recalled": len(draft_b["memories_used"]),
                        "decision": rev_b["decision"],
                        "follower_reaction": rev_b["follower_reaction"],
                        "edit_distance": edit_dist_b,
                        "voice_lesson_learned": voice_lesson_b,
                        "reason": rev_b["reason"],
                    }
                )
                completed_steps += 1
                run.progress_current = completed_steps
                db.commit()
                if config.delay_between_calls_s > 0:
                    await asyncio.sleep(config.delay_between_calls_s)

            if round_idx == 1 and arm_b_items:
                arm_b_examples["round_1"] = arm_b_items[0]
            if round_idx == rounds and arm_b_items:
                arm_b_examples[f"round_{rounds}"] = arm_b_items[0]

            # Allow Hindsight background consolidation before next round in Arm B
            if round_idx < rounds and config.consolidation_wait_s > 0:
                await asyncio.sleep(config.consolidation_wait_s)

            round_row = {
                "round": round_idx,
                "arm_a": _rate_summary(arm_a_items),
                "arm_b": _rate_summary(arm_b_items),
            }
            rounds_summary.append(round_row)

            run.current_round = round_idx
            run.progress_current = completed_steps
            run.results_json = {
                "source": "simulated_reviewer",
                "label": "Simulated reviewer (LLM judge) on synthetic data, not real customers",
                "brand_id": brand.id,
                "arm_b_bank_id": f"brand-{arm_b_bank_key}",
                "rounds": rounds_summary,
                "held_out": {
                    "arm_a": {"before": held_out_a_before, "after": None},
                    "arm_b": {"before": held_out_b_before, "after": None},
                },
                "arm_b_examples": arm_b_examples,
                "rate_limit_hits": draft_llm.rate_limit_hits + judge_llm.rate_limit_hits,
                "caveats": HONEST_CAVEATS,
            }
            db.commit()

        # Brief consolidation pause before held-out AFTER evaluation
        if config.consolidation_wait_s > 0:
            await asyncio.sleep(config.consolidation_wait_s)

        # 3. Held-out AFTER
        held_out_a_after = await _eval_held_out_arm(
            db, draft_llm, judge_llm,
            brand=brand,
            followers=followers,
            held_out=held_out_comments,
            use_memory=False,
            bank_key=None,
            run_id=run_id,
            arm="A",
            delay_s=config.delay_between_calls_s,
            phase_label="after",
            run=run,
            progress_offset=completed_steps,
        )
        completed_steps += len(held_out_comments)

        held_out_b_after = await _eval_held_out_arm(
            db, draft_llm, judge_llm,
            brand=brand,
            followers=followers,
            held_out=held_out_comments,
            use_memory=True,
            bank_key=arm_b_bank_key,
            run_id=run_id,
            arm="B",
            delay_s=config.delay_between_calls_s,
            phase_label="after",
            run=run,
            progress_offset=completed_steps,
        )
        completed_steps += len(held_out_comments)

        model_usage = _compute_model_usage(db, run_id, primary_model)
        runtime_s = round(time.monotonic() - started_at, 2)
        run.status = "completed"
        run.progress_current = total_steps
        run.completed_at = _utcnow()
        run.results_json = {
            "source": "simulated_reviewer",
            "label": "Simulated reviewer (LLM judge) on synthetic data, not real customers",
            "quick_mode": config.quick_mode,
            "brand_id": brand.id,
            "arm_b_bank_id": f"brand-{arm_b_bank_key}",
            "runtime_seconds": runtime_s,
            "rate_limit_hits": draft_llm.rate_limit_hits + judge_llm.rate_limit_hits,
            "primary_model": model_usage["primary_model"],
            "mixed_models": model_usage["mixed_models"],
            "fairness_warning": model_usage["fairness_warning"],
            "model_usage": model_usage["per_arm"],
            "non_primary_models_used": model_usage["non_primary_models_used"],
            "rounds": rounds_summary,
            "held_out": {
                "size": len(held_out_comments),
                "arm_a": {
                    "before": {k: v for k, v in held_out_a_before.items() if k != "samples"},
                    "after": {k: v for k, v in held_out_a_after.items() if k != "samples"},
                },
                "arm_b": {
                    "before": {k: v for k, v in held_out_b_before.items() if k != "samples"},
                    "after": {k: v for k, v in held_out_b_after.items() if k != "samples"},
                },
            },
            "arm_b_examples": arm_b_examples,
            "caveats": HONEST_CAVEATS,
        }
        db.commit()
        _save_experiment_file(run)
    except Exception as exc:
        logger.exception("Experiment run '%s' failed", run_id)
        try:
            run = db.execute(select(ExperimentRun).where(ExperimentRun.id == run_id)).scalar_one_or_none()
            if run is not None:
                run.status = "failed"
                run.error = str(exc)
                run.completed_at = _utcnow()
                db.commit()
        except Exception:
            pass
    finally:
        await draft_llm.close()
        await judge_llm.close()
        db.close()


def _serialize_run(run: ExperimentRun) -> dict[str, Any]:
    results = run.results_json or {}
    return {
        "run_id": run.id,
        "brand_id": run.brand_id,
        "status": run.status,
        "rounds_configured": run.rounds,
        "comments_per_round": run.comments_per_round,
        "current_round": run.current_round,
        "progress_current": run.progress_current,
        "progress_total": run.progress_total,
        "created_at": run.created_at.isoformat() if run.created_at else None,
        "completed_at": run.completed_at.isoformat() if run.completed_at else None,
        "error": run.error,
        "results": results,
        "caveats": results.get("caveats", HONEST_CAVEATS),
    }


def _save_experiment_file(run: ExperimentRun) -> Path:
    _EXPERIMENTS_DIR.mkdir(parents=True, exist_ok=True)
    out_path = _EXPERIMENTS_DIR / f"{run.id}.json"
    out_path.write_text(json.dumps(_serialize_run(run), indent=2), encoding="utf-8")
    return out_path


def start_experiment(
    db: Session,
    brand_id: str,
    config: ExperimentStartRequest,
) -> dict[str, Any]:
    """Create an ExperimentRun record and schedule background execution."""
    brand = db.execute(select(Brand).where(Brand.id == brand_id)).scalar_one_or_none()
    if brand is None:
        raise HTTPException(status_code=404, detail=f"Brand '{brand_id}' not found.")

    settings = get_settings()
    if config.quick_mode:
        rounds = 2
        comments_per_round = 3
    else:
        rounds = config.rounds if config.rounds is not None else settings.experiment_rounds
        comments_per_round = (
            config.comments_per_round
            if config.comments_per_round is not None
            else settings.experiment_comments_per_round
        )

    held_out_count = 4 if config.quick_mode else 10
    train_total = rounds * comments_per_round
    _select_experiment_comments(db, brand_id, train_count=train_total, held_out_count=held_out_count)

    run_id = uuid.uuid4().hex[:12]
    total_steps = (held_out_count * 4) + (train_total * 2)

    run = ExperimentRun(
        id=run_id,
        brand_id=brand_id,
        status="queued",
        rounds=rounds,
        comments_per_round=comments_per_round,
        current_round=0,
        progress_current=0,
        progress_total=total_steps,
        results_json={
            "source": "simulated_reviewer",
            "label": "Simulated reviewer (LLM judge) on synthetic data, not real customers",
            "quick_mode": config.quick_mode,
            "caveats": HONEST_CAVEATS,
        },
        created_at=_utcnow(),
    )
    db.add(run)
    db.commit()

    asyncio.create_task(_run_experiment_task(run_id, rounds, comments_per_round, config))

    return {
        "run_id": run_id,
        "brand_id": brand_id,
        "status": run.status,
        "quick_mode": config.quick_mode,
        "rounds": run.rounds,
        "comments_per_round": run.comments_per_round,
        "progress_total": run.progress_total,
        "label": "Simulated reviewer (LLM judge) on synthetic data, not real customers",
    }


def get_experiment_status(db: Session, run_id: str) -> dict[str, Any]:
    """Return persisted status, progress, and results for an experiment run."""
    run = db.execute(select(ExperimentRun).where(ExperimentRun.id == run_id)).scalar_one_or_none()
    if run is not None:
        return _serialize_run(run)

    file_path = _EXPERIMENTS_DIR / f"{run_id}.json"
    if file_path.is_file():
        return json.loads(file_path.read_text(encoding="utf-8"))

    raise HTTPException(status_code=404, detail=f"Experiment run '{run_id}' not found.")


def get_latest_experiment(db: Session, brand_id: str | None = None) -> dict[str, Any]:
    """Return the latest completed (or saved) experiment result without rerunning."""
    stmt = select(ExperimentRun).where(ExperimentRun.status == "completed")
    if brand_id:
        stmt = stmt.where(ExperimentRun.brand_id == brand_id)
    run = db.execute(stmt.order_by(ExperimentRun.completed_at.desc(), ExperimentRun.created_at.desc())).scalars().first()
    if run is not None:
        return _serialize_run(run)

    if _EXPERIMENTS_DIR.is_dir():
        candidates = sorted(
            _EXPERIMENTS_DIR.glob("*.json"),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        for path in candidates:
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                continue
            if not brand_id or data.get("brand_id") == brand_id:
                return data

    raise HTTPException(status_code=404, detail="No saved experiment results found.")
