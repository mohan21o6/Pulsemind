"""Business logic for memory backfill, reply drafting, decision loop, and ledger stats."""

from datetime import datetime, timezone
import json
import logging
import re
from typing import Any
import uuid

from fastapi import HTTPException
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app import memory, voice
from app.llm import GroqLLMClient, LLMError
from app.models import Brand, Comment, Draft, ExperimentRun, Follower
from app.schemas import CreateCommentRequest, DecisionRequest
from app.seed_data import seed_synthetic_data

logger = logging.getLogger(__name__)

MAX_COMMENT_LENGTH = 2000
BACKFILL_CHUNK_SIZE = 15


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _get_brand_or_404(db: Session, brand_id: str) -> Brand:
    brand = db.execute(select(Brand).where(Brand.id == brand_id)).scalar_one_or_none()
    if brand is None:
        raise HTTPException(status_code=404, detail=f"Brand '{brand_id}' not found.")
    return brand


def _validate_comment_text(text: str) -> str:
    cleaned = (text or "").strip()
    if not cleaned:
        raise HTTPException(status_code=422, detail="Comment text must not be empty.")
    if len(cleaned) > MAX_COMMENT_LENGTH:
        raise HTTPException(
            status_code=422,
            detail=f"Comment text exceeds maximum length of {MAX_COMMENT_LENGTH} characters.",
        )
    return cleaned


def _dedupe_memories(items: list[dict[str, Any]], limit: int = 10) -> list[dict[str, Any]]:
    seen: set[str] = set()
    merged: list[dict[str, Any]] = []
    for item in items:
        key = str(item.get("id") or item.get("text") or "")
        if not key or key in seen:
            continue
        seen.add(key)
        merged.append(item)
        if len(merged) >= limit:
            break
    return merged


async def backfill_brand_memory(db: Session, brand_id: str) -> dict[str, Any]:
    """Retain brand voice and historical follower interactions/outcomes into Hindsight."""
    brand = _get_brand_or_404(db, brand_id)

    followers = {
        f.id: f
        for f in db.execute(select(Follower).where(Follower.brand_id == brand_id)).scalars().all()
    }
    decided_comments = (
        db.execute(
            select(Comment)
            .where(Comment.brand_id == brand_id, Comment.status == "decided")
            .order_by(Comment.created_at.asc())
        )
        .scalars()
        .all()
    )
    historical_drafts = {
        d.comment_id: d
        for d in db.execute(
            select(Draft)
            .where(Draft.brand_id == brand_id, Draft.decision != "pending")
            .order_by(Draft.created_at.asc())
        )
        .scalars()
        .all()
    }

    items: list[dict[str, Any]] = [
        {
            "content": (
                f"Brand profile for {brand.name} ({brand.workspace_type}): "
                f"Tone and reply guidelines: {brand.tone}"
            ),
            "context": "brand_voice",
            "metadata": {"brand_id": brand_id, "kind": "brand_voice"},
        }
    ]

    for comment in decided_comments:
        follower = followers.get(comment.follower_id)
        follower_label = (
            f"{follower.display_name} ({follower.handle})" if follower else comment.follower_id
        )
        date_str = comment.created_at.strftime("%Y-%m-%d")
        draft = historical_drafts.get(comment.id)

        if draft is not None:
            reaction = draft.follower_reaction or "none"
            final_reply = draft.final_text or draft.draft_text
            if draft.decision == "rejected" or reaction == "negative":
                content = (
                    f"[{date_str}] FAILURE TO AVOID for {brand.name}: On {comment.platform}, "
                    f"{follower_label} commented: '{comment.text}'. "
                    f"Initial reply '{draft.draft_text}' was {draft.decision} (reaction: {reaction}). "
                    f"What worked instead: '{final_reply}'."
                )
            else:
                content = (
                    f"[{date_str}] Past interaction for {brand.name}: On {comment.platform}, "
                    f"{follower_label} commented: '{comment.text}'. "
                    f"Reply '{final_reply}' was {draft.decision} (follower reaction: {reaction})."
                )
        else:
            content = (
                f"[{date_str}] Past interaction for {brand.name}: On {comment.platform}, "
                f"{follower_label} commented: '{comment.text}'."
            )

        items.append(
            {
                "content": content,
                "timestamp": comment.created_at.isoformat(),
                "context": f"historical_{comment.platform}",
                "metadata": {
                    "brand_id": brand_id,
                    "comment_id": comment.id,
                    "follower": follower.display_name if follower else comment.follower_id,
                    "platform": comment.platform,
                },
            }
        )

    total_retained = 0
    chunks = [items[i : i + BACKFILL_CHUNK_SIZE] for i in range(0, len(items), BACKFILL_CHUNK_SIZE)]
    try:
        for idx, chunk in enumerate(chunks, start=1):
            await memory.retain_batch(
                brand_id=brand_id,
                items=chunk,
                document_id=f"backfill-{brand_id}-part-{idx}",
            )
            total_retained += len(chunk)
    except memory.MemoryError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return {
        "brand_id": brand_id,
        "bank_id": f"brand-{brand_id}",
        "retained_items": total_retained,
        "chunks": len(chunks),
    }


def _strip_code_fences(raw: str) -> str:
    """Remove leading/trailing markdown code fences if present."""
    cleaned = raw.strip()
    fence_match = re.match(r"^```(?:json)?\s*(.*?)\s*```$", cleaned, re.DOTALL | re.IGNORECASE)
    if fence_match:
        return fence_match.group(1).strip()
    return cleaned


def _parse_draft_json(raw: str, max_memory_idx: int) -> tuple[str, str, list[int]] | None:
    """Parse and validate strict JSON {'reply': str, 'why': str, 'memory_refs': [int]}."""
    cleaned = _strip_code_fences(raw)
    candidate = cleaned
    if not candidate.startswith("{"):
        start = candidate.find("{")
        end = candidate.rfind("}")
        if start != -1 and end > start:
            candidate = candidate[start : end + 1]
    try:
        data = json.loads(candidate)
    except (json.JSONDecodeError, TypeError):
        return None
    if not isinstance(data, dict):
        return None

    reply = data.get("reply")
    why = data.get("why", "")
    refs = data.get("memory_refs", [])
    if not isinstance(reply, str) or not reply.strip():
        return None
    if not isinstance(why, str):
        why = str(why)
    if not isinstance(refs, list):
        refs = []

    valid_refs: list[int] = []
    for ref in refs:
        if isinstance(ref, int) and not isinstance(ref, bool) and 0 <= ref < max_memory_idx:
            if ref not in valid_refs:
                valid_refs.append(ref)

    # Trim why to <= 25 words to respect prompt constraint
    why_words = why.strip().split()
    if len(why_words) > 25:
        why = " ".join(why_words[:25]).rstrip(".,;:") + "."
    else:
        why = why.strip()

    return reply.strip(), why, valid_refs


def _referenced_memory_texts(memories_used: list[dict[str, Any]], memory_refs: list[int]) -> list[str]:
    texts: list[str] = []
    for idx in memory_refs:
        if 0 <= idx < len(memories_used):
            text = (memories_used[idx].get("text") or "").strip()
            if text:
                texts.append(text)
    return texts


async def generate_draft(
    db: Session,
    comment_id: str,
    *,
    use_memory: bool = True,
    memory_bank_key: str | None = None,
    decided_by: str = "human",
    experiment_run_id: str | None = None,
    experiment_arm: str | None = None,
    update_comment_status: bool = True,
    llm_client: GroqLLMClient | None = None,
) -> dict[str, Any]:
    """Generate and persist a reply draft for a comment (with or without Hindsight memory)."""
    comment = db.execute(select(Comment).where(Comment.id == comment_id)).scalar_one_or_none()
    if comment is None:
        raise HTTPException(status_code=404, detail=f"Comment '{comment_id}' not found.")

    brand_id = comment.brand_id
    brand = _get_brand_or_404(db, brand_id)
    follower = db.execute(
        select(Follower).where(Follower.brand_id == brand_id, Follower.id == comment.follower_id)
    ).scalar_one_or_none()
    if follower is None:
        raise HTTPException(
            status_code=404,
            detail=f"Follower '{comment.follower_id}' not found for brand '{brand_id}'.",
        )

    comment_text = _validate_comment_text(comment.text)
    bank_key = memory_bank_key or brand_id

    memories_used: list[dict[str, Any]] = []
    memory_unavailable = False
    voice_lessons_used: list[str] = []
    voice_unavailable = False
    if use_memory:
        try:
            follower_memories = await memory.recall(
                brand_id=bank_key,
                query=(
                    f"Past interactions, complaints, preferences, and feedback from "
                    f"{follower.display_name} ({follower.handle})"
                ),
            )
            style_memories = await memory.recall(
                brand_id=bank_key,
                query=(
                    f"What reply style or tone worked or failed for this kind of comment: "
                    f"{comment_text[:300]}"
                ),
            )
            memories_used = _dedupe_memories(follower_memories + style_memories, limit=10)
        except memory.MemoryError as exc:
            logger.warning("Hindsight unavailable during draft for '%s': %s", comment_id, exc)
            memory_unavailable = True
            memories_used = []

        voice_lessons_used, voice_unavailable = await voice.recall_voice_lessons(
            brand_id=brand_id,
            comment_text=comment_text,
            bank_key=bank_key,
        )

    system_prompt = (
        f"You are the social media engagement assistant for {brand.name} ({brand.workspace_type}).\n"
        f"Brand tone: {brand.tone}\n\n"
        "STRICT RULES:\n"
        "1. Ground personalization ONLY in the indexed recalled memories below.\n"
        "2. Never invent product facts, prices, policies, order numbers, or dates.\n"
        "3. Use at most one or two relevant past details.\n"
        "4. Keep the reply under 60 words in the brand's tone.\n"
        "5. Do not contradict recalled memories.\n"
        "6. If a recalled memory describes a past failure, rejection, or disliked style, avoid that style.\n"
        "7. Conflict rule: follower-specific memories win over general style rules; never let a style rule override facts.\n"
        "8. Return STRICT JSON ONLY (no markdown fences or extra text) matching:\n"
        '   {"reply": "<reply text>", "why": "<one short sentence <= 25 words explaining how memories shaped the reply>", "memory_refs": [<int indexes from recalled memories>]}'
    )

    if memories_used:
        memory_lines = [
            f"[{idx}] {m.get('text', '')}"
            for idx, m in enumerate(memories_used)
            if m.get("text")
        ]
        memory_block = "\n".join(memory_lines) if memory_lines else "None."
    else:
        memory_block = "None (no recalled memories; set memory_refs to [] and explain brand-tone-only reply)."

    if voice_lessons_used:
        voice_block = "\n".join(f"- {rule}" for rule in voice_lessons_used)
    else:
        voice_block = "None yet."

    user_prompt = (
        f"Platform: {comment.platform}\n"
        f"Follower: {follower.display_name} ({follower.handle})\n"
        f"Comment: {comment_text}\n\n"
        f"Recalled memories (0-indexed):\n{memory_block}\n\n"
        f"Style rules learned from past edits (follow these):\n{voice_block}\n\n"
        'Respond with valid JSON: {"reply": ..., "why": ..., "memory_refs": [...]}.'
    )

    owns_llm = llm_client is None
    llm = llm_client or GroqLLMClient()
    messages = [
        {"role": "system", "content": system_prompt},
        {"role": "user", "content": user_prompt},
    ]

    parsed: tuple[str, str, list[int]] | None = None
    last_raw = ""
    last_model = llm.primary_model
    fallback_used = False

    try:
        for attempt in range(2):
            attempt_messages = list(messages)
            if attempt == 1:
                attempt_messages.append(
                    {
                        "role": "user",
                        "content": (
                            "Your previous output was not valid JSON matching "
                            '{"reply": str, "why": str, "memory_refs": [int]}. '
                            "Return ONLY the raw JSON object."
                        ),
                    }
                )
            llm_res = await llm.chat_completion(
                messages=attempt_messages,
                temperature=0.25 if attempt == 0 else 0.1,
                max_tokens=2000,
            )
            last_raw = (llm_res.get("content") or "").strip()
            last_model = llm_res["model"]
            fallback_used = fallback_used or bool(llm_res.get("fallback_used", False))
            parsed = _parse_draft_json(last_raw, len(memories_used))
            if parsed is not None:
                break
    except LLMError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    finally:
        if owns_llm:
            await llm.close()

    if parsed is not None:
        draft_text, why, memory_refs = parsed
    else:
        logger.warning("Failed to parse JSON draft for '%s'; falling back to plain text.", comment_id)
        draft_text = _strip_code_fences(last_raw)
        why = ""
        memory_refs = []

    actually_used_memory = bool(use_memory and not memory_unavailable)
    referenced_memories = _referenced_memory_texts(memories_used, memory_refs)

    draft = Draft(
        comment_id=comment.id,
        brand_id=brand_id,
        draft_text=draft_text,
        used_memory=actually_used_memory,
        memories_used=memories_used,
        model=last_model,
        why=why,
        memory_refs=memory_refs,
        created_at=_utcnow(),
        decision="pending",
        decided_by=decided_by,
        experiment_run_id=experiment_run_id,
        experiment_arm=experiment_arm,
    )
    db.add(draft)
    if update_comment_status and comment.status == "new":
        comment.status = "drafted"
    db.commit()
    db.refresh(draft)

    return {
        "draft_id": draft.id,
        "comment_id": comment.id,
        "brand_id": brand_id,
        "draft_text": draft.draft_text,
        "why": draft.why,
        "memory_refs": draft.memory_refs,
        "referenced_memories": referenced_memories,
        "used_memory": draft.used_memory,
        "memory_requested": use_memory,
        "memory_unavailable": memory_unavailable,
        "memories_used": memories_used,
        "voice_lessons_used": voice_lessons_used,
        "voice_unavailable": voice_unavailable,
        "model": draft.model,
        "fallback_used": fallback_used,
        "decided_by": draft.decided_by,
        "created_at": draft.created_at,
    }


async def compare_drafts(db: Session, comment_id: str) -> dict[str, Any]:
    """Generate side-by-side drafts without memory and with memory for a comment."""
    without_mem = await generate_draft(db, comment_id, use_memory=False)
    with_mem = await generate_draft(db, comment_id, use_memory=True)

    brand_id = with_mem["brand_id"]
    comment = db.execute(
        select(Comment).where(Comment.brand_id == brand_id, Comment.id == comment_id)
    ).scalar_one()
    follower = db.execute(
        select(Follower).where(Follower.brand_id == brand_id, Follower.id == comment.follower_id)
    ).scalar_one()

    return {
        "comment_id": comment.id,
        "brand_id": brand_id,
        "follower": {
            "id": follower.id,
            "handle": follower.handle,
            "display_name": follower.display_name,
        },
        "comment_text": comment.text,
        "without_memory": without_mem,
        "with_memory": with_mem,
        "memories_used": with_mem["memories_used"],
        "memory_unavailable": with_mem["memory_unavailable"],
    }


async def record_decision(
    db: Session,
    draft_id: int,
    payload: DecisionRequest,
) -> dict[str, Any]:
    """Save a draft decision and retain the outcome into the brand's Hindsight bank."""
    draft = db.execute(select(Draft).where(Draft.id == draft_id)).scalar_one_or_none()
    if draft is None:
        raise HTTPException(status_code=404, detail=f"Draft '{draft_id}' not found.")

    brand_id = draft.brand_id
    brand = _get_brand_or_404(db, brand_id)
    comment = db.execute(
        select(Comment).where(Comment.brand_id == brand_id, Comment.id == draft.comment_id)
    ).scalar_one_or_none()
    if comment is None:
        raise HTTPException(
            status_code=404,
            detail=f"Comment '{draft.comment_id}' not found for brand '{brand_id}'.",
        )
    follower = db.execute(
        select(Follower).where(Follower.brand_id == brand_id, Follower.id == comment.follower_id)
    ).scalar_one_or_none()
    if follower is None:
        raise HTTPException(
            status_code=404,
            detail=f"Follower '{comment.follower_id}' not found for brand '{brand_id}'.",
        )

    if payload.decision == "edited" and not payload.final_text:
        raise HTTPException(
            status_code=422,
            detail="final_text is required when decision is 'edited'.",
        )

    final_text = payload.final_text
    if payload.decision == "approved" and final_text is None:
        final_text = draft.draft_text

    now = _utcnow()
    draft.decision = payload.decision
    draft.final_text = final_text
    draft.follower_reaction = payload.follower_reaction
    draft.decided_at = now
    comment.status = "decided"
    db.commit()
    db.refresh(draft)

    reaction = payload.follower_reaction
    if payload.decision == "rejected" or reaction == "negative":
        fact = (
            f"FAILURE TO AVOID for {brand.name}: Reply to {follower.display_name} ({follower.handle}) "
            f"about '{comment.text}' on {comment.platform} was {payload.decision}. "
            f"Rejected/problematic draft: '{draft.draft_text}'. "
            f"Final reply: '{final_text or 'none sent'}'. "
            f"Follower reaction: {reaction}. Tone used: {brand.tone}. "
            "Avoid repeating this mistake on similar comments."
        )
    else:
        fact = (
            f"Reply outcome for {brand.name}: Reply to {follower.display_name} ({follower.handle}) "
            f"about '{comment.text}' on {comment.platform}: draft was {payload.decision}. "
            f"Final reply: '{final_text or draft.draft_text}'. "
            f"Follower reaction: {reaction}. Tone used: {brand.tone}."
        )

    memory_retained = False
    memory_unavailable = False
    try:
        await memory.retain(
            brand_id=brand_id,
            text=fact,
            timestamp=now.isoformat(),
            context="draft_decision_outcome",
            metadata={
                "brand_id": brand_id,
                "draft_id": str(draft.id),
                "comment_id": comment.id,
                "decision": payload.decision,
                "follower_reaction": reaction,
                "follower": follower.display_name,
            },
        )
        memory_retained = True
    except memory.MemoryError as exc:
        logger.warning("Hindsight unavailable while retaining decision %s: %s", draft_id, exc)
        memory_unavailable = True

    edit_analysis: dict[str, Any] | None = None
    if payload.decision == "edited":
        edit_analysis = await voice.analyze_and_retain_edit(
            brand_id=brand_id,
            comment_text=comment.text,
            draft_text=draft.draft_text,
            final_text=final_text or "",
        )
        draft.edit_distance = edit_analysis["edit_distance"]
        draft.voice_lesson = edit_analysis["voice_lesson"]
        db.commit()
        db.refresh(draft)

    return {
        "draft_id": draft.id,
        "comment_id": comment.id,
        "brand_id": brand_id,
        "decision": draft.decision,
        "final_text": draft.final_text,
        "follower_reaction": draft.follower_reaction,
        "decided_at": draft.decided_at,
        "memory_retained": memory_retained,
        "memory_unavailable": memory_unavailable,
        "retained_fact": fact if memory_retained else None,
        "edit_distance": draft.edit_distance,
        "voice_lesson": draft.voice_lesson,
        "voice_lesson_category": edit_analysis.get("category") if edit_analysis else None,
        "voice_lesson_applies_to": edit_analysis.get("applies_to") if edit_analysis else None,
        "voice_lesson_status": edit_analysis.get("status") if edit_analysis else None,
        "diff_features": edit_analysis.get("diff_features") if edit_analysis else None,
    }


def _summarize_draft_group(rows: list[Draft]) -> dict[str, Any]:
    total = len(rows)
    decided = [r for r in rows if r.decision != "pending"]
    decided_count = len(decided)
    approved = sum(1 for r in decided if r.decision == "approved")
    edited = sum(1 for r in decided if r.decision == "edited")
    rejected = sum(1 for r in decided if r.decision == "rejected")
    pending = total - decided_count
    return {
        "total": total,
        "pending": pending,
        "decided": decided_count,
        "approved": approved,
        "edited": edited,
        "rejected": rejected,
        "approval_rate": round(approved / decided_count, 4) if decided_count else 0.0,
        "edit_rate": round(edited / decided_count, 4) if decided_count else 0.0,
    }


def _build_batches(decided_drafts: list[Draft]) -> list[dict[str, Any]]:
    batches: list[dict[str, Any]] = []
    for batch_num, idx in enumerate(range(0, len(decided_drafts), 5), start=1):
        chunk = decided_drafts[idx : idx + 5]
        size = len(chunk)
        approved = sum(1 for d in chunk if d.decision == "approved")
        edited = sum(1 for d in chunk if d.decision == "edited")
        rejected = sum(1 for d in chunk if d.decision == "rejected")
        batches.append(
            {
                "batch": batch_num,
                "count": size,
                "approved": approved,
                "edited": edited,
                "rejected": rejected,
                "approval_rate": round(approved / size, 4),
                "edit_rate": round(edited / size, 4),
            }
        )
    return batches


def get_ledger_stats(db: Session, brand_id: str) -> dict[str, Any]:
    """Return ledger stats separating human decisions from simulated experiment arms."""
    _get_brand_or_404(db, brand_id)

    all_drafts = (
        db.execute(
            select(Draft)
            .where(Draft.brand_id == brand_id)
            .order_by(Draft.created_at.asc(), Draft.id.asc())
        )
        .scalars()
        .all()
    )
    decided_drafts = (
        db.execute(
            select(Draft)
            .where(Draft.brand_id == brand_id, Draft.decision != "pending")
            .order_by(Draft.decided_at.asc(), Draft.id.asc())
        )
        .scalars()
        .all()
    )

    human_all = [d for d in all_drafts if (d.decided_by or "human") == "human"]
    human_decided = [d for d in decided_drafts if (d.decided_by or "human") == "human"]
    sim_all = [d for d in all_drafts if d.decided_by == "simulated_reviewer"]
    sim_decided = [d for d in decided_drafts if d.decided_by == "simulated_reviewer"]

    human_with_mem = [d for d in human_all if d.used_memory]
    human_without_mem = [d for d in human_all if not d.used_memory]

    sim_arm_a_all = [d for d in sim_all if d.experiment_arm == "A"]
    sim_arm_b_all = [d for d in sim_all if d.experiment_arm == "B"]
    sim_arm_a_decided = [d for d in sim_decided if d.experiment_arm == "A"]
    sim_arm_b_decided = [d for d in sim_decided if d.experiment_arm == "B"]

    human_batches = _build_batches(human_decided)
    human_with_mem_summary = _summarize_draft_group(human_with_mem)
    human_without_mem_summary = _summarize_draft_group(human_without_mem)

    return {
        "brand_id": brand_id,
        "source": "human",
        "total_decisions": len(human_decided),
        "batches": human_batches,
        "with_memory": human_with_mem_summary,
        "without_memory": human_without_mem_summary,
        "human": {
            "source": "human",
            "total_decisions": len(human_decided),
            "batches": human_batches,
            "with_memory": human_with_mem_summary,
            "without_memory": human_without_mem_summary,
        },
        "simulated": {
            "source": "simulated_reviewer",
            "total_decisions": len(sim_decided),
            "arm_a": _summarize_draft_group(sim_arm_a_all),
            "arm_b": _summarize_draft_group(sim_arm_b_all),
            "batches_arm_a": _build_batches(sim_arm_a_decided),
            "batches_arm_b": _build_batches(sim_arm_b_decided),
        },
    }


def get_brand_inbox(db: Session, brand_id: str) -> dict[str, Any]:
    """Return all comments for a brand with follower info and latest draft."""
    brand = _get_brand_or_404(db, brand_id)

    followers = {
        f.id: f
        for f in db.execute(select(Follower).where(Follower.brand_id == brand_id)).scalars().all()
    }
    comments = (
        db.execute(
            select(Comment)
            .where(Comment.brand_id == brand_id)
            .order_by(Comment.created_at.desc())
        )
        .scalars()
        .all()
    )
    drafts = (
        db.execute(
            select(Draft)
            .where(Draft.brand_id == brand_id, Draft.experiment_run_id.is_(None))
            .order_by(Draft.created_at.desc(), Draft.id.desc())
        )
        .scalars()
        .all()
    )
    latest_draft_by_comment: dict[str, Draft] = {}
    for draft in drafts:
        if draft.comment_id not in latest_draft_by_comment:
            latest_draft_by_comment[draft.comment_id] = draft

    items: list[dict[str, Any]] = []
    for comment in comments:
        follower = followers.get(comment.follower_id)
        latest = latest_draft_by_comment.get(comment.id)
        items.append(
            {
                "comment_id": comment.id,
                "platform": comment.platform,
                "text": comment.text,
                "created_at": comment.created_at,
                "status": comment.status,
                "follower": {
                    "id": follower.id,
                    "handle": follower.handle,
                    "display_name": follower.display_name,
                }
                if follower
                else None,
                "latest_draft": {
                    "draft_id": latest.id,
                    "draft_text": latest.draft_text,
                    "why": latest.why or "",
                    "memory_refs": latest.memory_refs or [],
                    "referenced_memories": _referenced_memory_texts(
                        latest.memories_used or [], latest.memory_refs or []
                    ),
                    "used_memory": latest.used_memory,
                    "memories_used": latest.memories_used,
                    "model": latest.model,
                    "decision": latest.decision,
                    "final_text": latest.final_text,
                    "follower_reaction": latest.follower_reaction,
                    "decided_by": latest.decided_by or "human",
                    "edit_distance": latest.edit_distance,
                    "voice_lesson": latest.voice_lesson,
                    "created_at": latest.created_at,
                    "decided_at": latest.decided_at,
                }
                if latest
                else None,
            }
        )

    return {
        "brand": {
            "id": brand.id,
            "name": brand.name,
            "workspace_type": brand.workspace_type,
            "tone": brand.tone,
            "approval_mode": brand.approval_mode,
        },
        "total_comments": len(items),
        "comments": items,
    }


def list_brands(db: Session) -> list[dict[str, Any]]:
    """Return all configured brands."""
    brands = db.execute(select(Brand).order_by(Brand.name.asc())).scalars().all()
    return [
        {
            "id": b.id,
            "name": b.name,
            "workspace_type": b.workspace_type,
            "tone": b.tone,
            "approval_mode": b.approval_mode,
        }
        for b in brands
    ]


def list_followers(db: Session, brand_id: str) -> list[dict[str, Any]]:
    """Return all followers belonging to a brand."""
    _get_brand_or_404(db, brand_id)
    followers = (
        db.execute(
            select(Follower)
            .where(Follower.brand_id == brand_id)
            .order_by(Follower.display_name.asc())
        )
        .scalars()
        .all()
    )
    return [
        {
            "id": f.id,
            "brand_id": f.brand_id,
            "handle": f.handle,
            "display_name": f.display_name,
        }
        for f in followers
    ]


def create_live_comment(
    db: Session,
    brand_id: str,
    payload: CreateCommentRequest,
) -> dict[str, Any]:
    """Create a new live comment for an existing follower handle in a brand."""
    _get_brand_or_404(db, brand_id)
    raw_handle = payload.follower_handle.strip()
    normalized = raw_handle if raw_handle.startswith("@") else f"@{raw_handle}"

    follower = db.execute(
        select(Follower).where(
            Follower.brand_id == brand_id,
            func.lower(Follower.handle) == normalized.lower(),
        )
    ).scalar_one_or_none()
    if follower is None:
        raise HTTPException(
            status_code=404,
            detail=f"Follower handle '{normalized}' not found for brand '{brand_id}'.",
        )

    comment_text = _validate_comment_text(payload.text)
    now = _utcnow()
    comment = Comment(
        id=f"{brand_id[:2]}-live-{uuid.uuid4().hex[:8]}",
        brand_id=brand_id,
        follower_id=follower.id,
        platform=payload.platform.lower(),
        text=comment_text,
        created_at=now,
        status="new",
    )
    db.add(comment)
    db.commit()
    db.refresh(comment)

    return {
        "comment_id": comment.id,
        "brand_id": comment.brand_id,
        "platform": comment.platform,
        "text": comment.text,
        "created_at": comment.created_at,
        "status": comment.status,
        "follower": {
            "id": follower.id,
            "handle": follower.handle,
            "display_name": follower.display_name,
        },
        "latest_draft": None,
    }


async def search_brand_memory(db: Session, brand_id: str, query: str) -> dict[str, Any]:
    """Recall raw Hindsight memories for a single brand."""
    _get_brand_or_404(db, brand_id)
    cleaned_query = (query or "").strip()
    if not cleaned_query:
        raise HTTPException(status_code=422, detail="Search query 'q' must not be empty.")
    try:
        results = await memory.recall(brand_id=brand_id, query=cleaned_query)
    except memory.MemoryError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    return {
        "brand_id": brand_id,
        "bank_id": f"brand-{brand_id}",
        "query": cleaned_query,
        "results": results,
    }


DEMO_BRAND_IDS = ("urbanthread", "brewbox")


async def reset_demo_data(db: Session) -> dict[str, Any]:
    """Delete and recreate demo Hindsight banks, reset only demo SQLite rows, reseed, and backfill."""
    deleted_banks: dict[str, bool] = {}
    for brand_id in DEMO_BRAND_IDS:
        try:
            deleted_banks[f"brand-{brand_id}"] = await memory.delete_bank(brand_id)
            await memory.ensure_bank(brand_id)
        except memory.MemoryError as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc

    # Delete ONLY demo brand records; never touch non-demo brands.
    db.execute(delete(Draft).where(Draft.brand_id.in_(DEMO_BRAND_IDS)))
    db.execute(delete(Comment).where(Comment.brand_id.in_(DEMO_BRAND_IDS)))
    db.execute(delete(Follower).where(Follower.brand_id.in_(DEMO_BRAND_IDS)))
    db.execute(delete(ExperimentRun).where(ExperimentRun.brand_id.in_(DEMO_BRAND_IDS)))
    db.execute(delete(Brand).where(Brand.id.in_(DEMO_BRAND_IDS)))
    db.commit()

    seed_summary = seed_synthetic_data(db)

    backfill_summary: dict[str, Any] = {}
    for brand_id in DEMO_BRAND_IDS:
        backfill_summary[brand_id] = await backfill_brand_memory(db, brand_id)

    return {
        "status": "reset_complete",
        "method": "hindsight_delete_bank",
        "deleted_banks": deleted_banks,
        "seed_summary": seed_summary,
        "backfill": backfill_summary,
    }
