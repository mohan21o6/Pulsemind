"""Voice learning from edits: deterministic diff analysis, lesson extraction, Hindsight retention, and stats."""

from datetime import datetime, timezone
from difflib import SequenceMatcher
import json
import logging
import re
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import memory
from app.llm import GroqLLMClient, LLMError
from app.models import Brand, Draft

logger = logging.getLogger(__name__)

VALID_CATEGORIES = ("tone", "length", "content", "structure", "politeness")
VALID_APPLIES_TO = ("sizing", "shipping", "price", "praise", "complaint", "general")
MAX_VOICE_LESSONS_PER_DRAFT = 5

_EMOJI_RE = re.compile(r"[\U0001F300-\U0001FAFF\u2600-\u27BF]")
_GREETING_RE = re.compile(
    r"^\s*(?:hey|hi|hello|dear|good\s+(?:morning|afternoon|evening)|thanks|thank\s+you)\b",
    re.IGNORECASE,
)
_SIGNOFF_RE = re.compile(
    r"(?:cheers|best|thanks|thank\s+you|warmly|regards|happy\s+brewing|team\s+\w+)[\s!.—-]*$",
    re.IGNORECASE,
)


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def classify_comment_type(comment_text: str) -> str:
    """Lightweight deterministic comment type classifier for targeted voice recall."""
    low = (comment_text or "").lower()
    if any(k in low for k in ("size", "sizing", "fit", "tight", "small", "large", "shrink", "medium", "exchange")):
        return "sizing"
    if any(k in low for k in ("ship", "shipping", "transit", "track", "tracking", "delay", "delayed", "customs", "dispatch", "label", "stuck", "arrive")):
        return "shipping"
    if any(k in low for k in ("price", "cost", "$", "rs", "discount", "bundle", "expensive", "overpriced", "subscription")):
        return "price"
    if any(k in low for k in ("love", "loving", "great", "solid", "awesome", "unreal", "crisp", "best", "sweetest")):
        return "praise"
    if any(k in low for k in ("stale", "old", "wrong", "broken", "complaint", "garbage", "scam", "issue", "problem")):
        return "complaint"
    return "general"


def compute_diff_features(draft_text: str, final_text: str) -> dict[str, Any]:
    """Compute deterministic diff features between draft_text and final_text."""
    draft_clean = (draft_text or "").strip()
    final_clean = (final_text or "").strip()

    similarity = SequenceMatcher(None, draft_clean, final_clean).ratio()
    edit_distance = round(max(0.0, min(1.0, 1.0 - similarity)), 4)

    draft_words = len(draft_clean.split())
    final_words = len(final_clean.split())
    draft_emojis = len(_EMOJI_RE.findall(draft_clean))
    final_emojis = len(_EMOJI_RE.findall(final_clean))
    draft_excl = draft_clean.count("!")
    final_excl = final_clean.count("!")

    had_greeting = bool(_GREETING_RE.search(draft_clean))
    has_greeting = bool(_GREETING_RE.search(final_clean))
    if not had_greeting and has_greeting:
        greeting_change = "added"
    elif had_greeting and not has_greeting:
        greeting_change = "removed"
    else:
        greeting_change = "unchanged"

    had_signoff = bool(_SIGNOFF_RE.search(draft_clean))
    has_signoff = bool(_SIGNOFF_RE.search(final_clean))
    if not had_signoff and has_signoff:
        signoff_change = "added"
    elif had_signoff and not has_signoff:
        signoff_change = "removed"
    else:
        signoff_change = "unchanged"

    return {
        "similarity": round(similarity, 4),
        "edit_distance": edit_distance,
        "word_count_draft": draft_words,
        "word_count_final": final_words,
        "word_count_delta": final_words - draft_words,
        "emoji_count_draft": draft_emojis,
        "emoji_count_final": final_emojis,
        "emoji_count_delta": final_emojis - draft_emojis,
        "exclamation_count_draft": draft_excl,
        "exclamation_count_final": final_excl,
        "exclamation_count_delta": final_excl - draft_excl,
        "greeting_change": greeting_change,
        "signoff_change": signoff_change,
    }


def _parse_lesson_json(raw: str) -> dict[str, str] | None:
    cleaned = (raw or "").strip()
    fence = re.match(r"^```(?:json)?\s*(.*?)\s*```$", cleaned, re.DOTALL | re.IGNORECASE)
    if fence:
        cleaned = fence.group(1).strip()
    if not cleaned.startswith("{"):
        start = cleaned.find("{")
        end = cleaned.rfind("}")
        if start != -1 and end > start:
            cleaned = cleaned[start : end + 1]
    try:
        data = json.loads(cleaned)
    except (json.JSONDecodeError, TypeError):
        return None
    if not isinstance(data, dict):
        return None

    lesson = data.get("lesson")
    category = str(data.get("category", "tone")).strip().lower()
    applies_to = str(data.get("applies_to", "general")).strip().lower()
    if not isinstance(lesson, str) or not lesson.strip():
        return None

    words = lesson.strip().split()
    if len(words) > 20:
        lesson = " ".join(words[:20]).rstrip(".,;:") + "."
    else:
        lesson = lesson.strip()

    if category not in VALID_CATEGORIES:
        category = "tone"
    if applies_to not in VALID_APPLIES_TO:
        applies_to = "general"

    return {"lesson": lesson, "category": category, "applies_to": applies_to}


def _is_voice_lesson_item(item: dict[str, Any]) -> bool:
    meta = item.get("metadata")
    if isinstance(meta, dict) and meta.get("type") == "voice_lesson":
        return True
    ctx = str(item.get("context") or "").lower()
    if "voice_lesson" in ctx:
        return True
    text = str(item.get("text") or "")
    low = text.lower()
    return (
        "voice lesson" in low
        or "reinforced:" in low
        or "style rule" in low
    )


async def _find_similar_lesson(bank_key: str, lesson: str, applies_to: str) -> str | None:
    """Return an existing near-duplicate lesson text if one already exists in the brand bank."""
    try:
        existing = await memory.recall(
            brand_id=bank_key,
            query=f"VOICE LESSON {applies_to}: {lesson}",
        )
    except memory.MemoryError:
        return None

    target = lesson.lower()
    for item in existing:
        if not _is_voice_lesson_item(item):
            continue
        text = (item.get("text") or "").strip()
        if not text:
            continue
        if SequenceMatcher(None, target, text.lower()).ratio() >= 0.72 or target in text.lower():
            return text
    return None


async def analyze_and_retain_edit(
    *,
    brand_id: str,
    comment_text: str,
    draft_text: str,
    final_text: str,
    bank_key: str | None = None,
    llm_client: GroqLLMClient | None = None,
) -> dict[str, Any]:
    """Compute edit diff, extract a reusable voice lesson via Groq, and retain it into Hindsight."""
    features = compute_diff_features(draft_text, final_text)
    edit_distance = features["edit_distance"]

    if not (final_text or "").strip() or features["similarity"] > 0.95:
        return {
            "edit_distance": edit_distance,
            "diff_features": features,
            "voice_lesson": None,
            "category": None,
            "applies_to": None,
            "status": "skipped_trivial",
        }

    default_applies = classify_comment_type(comment_text)
    system_prompt = (
        "You extract one reusable brand writing style rule from an editor's revision.\n"
        "STRICT RULES:\n"
        "1. Base the lesson ONLY on the observed draft vs final_text diff and deterministic features.\n"
        "2. Do NOT invent product facts, prices, policies, follower names, or dates.\n"
        "3. Return STRICT JSON ONLY matching:\n"
        '{"lesson": "<one short imperative style rule, max 20 words>", '
        '"category": "tone"|"length"|"content"|"structure"|"politeness", '
        '"applies_to": "sizing"|"shipping"|"price"|"praise"|"complaint"|"general"}'
    )
    user_prompt = (
        f"Comment category hint: {default_applies}\n"
        f"Original draft: {draft_text}\n"
        f"Edited final reply: {final_text}\n"
        f"Deterministic diff features: {json.dumps(features)}\n"
        "Extract the single clearest style lesson."
    )

    owns_llm = llm_client is None
    parsed: dict[str, str] | None = None
    try:
        llm = llm_client or GroqLLMClient(max_retries=2, base_backoff_seconds=0.5)
        try:
            for attempt in range(2):
                msgs = [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ]
                if attempt == 1:
                    msgs.append({"role": "user", "content": "Return ONLY valid raw JSON."})
                res = await llm.chat_completion(
                    messages=msgs,
                    temperature=0.1,
                    max_tokens=500,
                )
                parsed = _parse_lesson_json(res.get("content") or "")
                if parsed is not None:
                    break
        finally:
            if owns_llm:
                await llm.close()
    except (LLMError, Exception) as exc:
        logger.warning("Voice lesson extraction skipped due to LLM error: %s", exc)
        return {
            "edit_distance": edit_distance,
            "diff_features": features,
            "voice_lesson": None,
            "category": None,
            "applies_to": None,
            "status": "skipped_error",
        }

    if parsed is None:
        return {
            "edit_distance": edit_distance,
            "diff_features": features,
            "voice_lesson": None,
            "category": None,
            "applies_to": None,
            "status": "skipped_error",
        }

    lesson = parsed["lesson"]
    category = parsed["category"]
    applies_to = parsed["applies_to"]
    target_bank = bank_key or brand_id
    date_str = _utcnow().strftime("%Y-%m-%d")

    similar = await _find_similar_lesson(target_bank, lesson, applies_to)
    if similar:
        fact = (
            f"Reinforced: VOICE LESSON (applies to {applies_to} replies, {category}): "
            f"{lesson} Reinforced from an edit on {date_str}."
        )
        status = "reinforced"
    else:
        fact = (
            f"VOICE LESSON (applies to {applies_to} replies, {category}): "
            f"{lesson} Learned from an edit on {date_str}."
        )
        status = "learned"

    try:
        await memory.retain(
            brand_id=target_bank,
            text=fact,
            timestamp=_utcnow().isoformat(),
            context="voice_lesson",
            metadata={
                "type": "voice_lesson",
                "category": category,
                "applies_to": applies_to,
                "brand_id": brand_id,
            },
        )
    except memory.MemoryError as exc:
        logger.warning("Hindsight unavailable while retaining voice lesson: %s", exc)
        status = "skipped_retain_error"

    return {
        "edit_distance": edit_distance,
        "diff_features": features,
        "voice_lesson": lesson,
        "category": category,
        "applies_to": applies_to,
        "status": status,
    }


async def recall_voice_lessons(
    brand_id: str,
    comment_text: str,
    *,
    bank_key: str | None = None,
    limit: int = MAX_VOICE_LESSONS_PER_DRAFT,
) -> tuple[list[str], bool]:
    """Recall up to `limit` voice style lessons for the brand. Returns (lessons, voice_unavailable)."""
    target_bank = bank_key or brand_id
    comment_type = classify_comment_type(comment_text)
    query = f"brand voice style rules and edit lessons for {comment_type} replies"

    try:
        results = await memory.recall(brand_id=target_bank, query=query)
    except memory.MemoryError as exc:
        logger.warning("Hindsight voice recall unavailable for '%s': %s", target_bank, exc)
        return [], True

    lessons: list[str] = []
    seen: set[str] = set()
    for item in results:
        if not _is_voice_lesson_item(item):
            continue
        text = (item.get("text") or "").strip()
        if not text or text in seen:
            continue
        seen.add(text)
        lessons.append(text)
        if len(lessons) >= limit:
            break

    return lessons, False


async def get_brand_voice_lessons(brand_id: str) -> dict[str, Any]:
    """Recall stored voice lessons from Hindsight for a brand."""
    try:
        raw_results = await memory.recall(
            brand_id=brand_id,
            query="VOICE LESSON brand voice style rules learned from edits",
        )
    except memory.MemoryError as exc:
        return {
            "brand_id": brand_id,
            "bank_id": f"brand-{brand_id}",
            "voice_unavailable": True,
            "error": str(exc),
            "lessons": [],
        }

    lessons: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in raw_results:
        if not _is_voice_lesson_item(item):
            continue
        text = (item.get("text") or "").strip()
        if not text or text in seen:
            continue
        seen.add(text)
        meta = item.get("metadata") if isinstance(item.get("metadata"), dict) else {}
        lessons.append(
            {
                "id": item.get("id"),
                "text": text,
                "category": meta.get("category"),
                "applies_to": meta.get("applies_to"),
                "occurred_start": item.get("occurred_start"),
            }
        )

    return {
        "brand_id": brand_id,
        "bank_id": f"brand-{brand_id}",
        "voice_unavailable": False,
        "lessons": lessons,
    }


def _build_voice_batches(decided_rows: list[Draft]) -> list[dict[str, Any]]:
    batches: list[dict[str, Any]] = []
    for batch_num, idx in enumerate(range(0, len(decided_rows), 5), start=1):
        chunk = decided_rows[idx : idx + 5]
        size = len(chunk)
        edited = [d for d in chunk if d.decision == "edited"]
        dists = [d.edit_distance for d in edited if d.edit_distance is not None]
        batches.append(
            {
                "batch": batch_num,
                "count": size,
                "edited": len(edited),
                "edit_rate": round(len(edited) / size, 4) if size else 0.0,
                "avg_edit_distance": round(sum(dists) / len(dists), 4) if dists else None,
            }
        )
    return batches


def _summarize_voice_group(decided_rows: list[Draft]) -> dict[str, Any]:
    total = len(decided_rows)
    edited = [d for d in decided_rows if d.decision == "edited"]
    dists = [d.edit_distance for d in edited if d.edit_distance is not None]
    return {
        "decided": total,
        "edited": len(edited),
        "edit_rate": round(len(edited) / total, 4) if total else 0.0,
        "avg_edit_distance": round(sum(dists) / len(dists), 4) if dists else None,
        "batches": _build_voice_batches(decided_rows),
    }


def get_voice_stats(db: Session, brand_id: str) -> dict[str, Any]:
    """Return batch edit_rate and avg_edit_distance separated by memory usage and decided_by."""
    brand = db.execute(select(Brand).where(Brand.id == brand_id)).scalar_one_or_none()
    if brand is None:
        from fastapi import HTTPException

        raise HTTPException(status_code=404, detail=f"Brand '{brand_id}' not found.")

    decided_rows = (
        db.execute(
            select(Draft)
            .where(Draft.brand_id == brand_id, Draft.decision != "pending")
            .order_by(Draft.decided_at.asc(), Draft.id.asc())
        )
        .scalars()
        .all()
    )

    human_rows = [d for d in decided_rows if (d.decided_by or "human") == "human"]
    sim_rows = [d for d in decided_rows if d.decided_by == "simulated_reviewer"]

    total_lessons = sum(1 for d in decided_rows if d.voice_lesson)
    human_lessons = sum(1 for d in human_rows if d.voice_lesson)
    sim_lessons = sum(1 for d in sim_rows if d.voice_lesson)

    return {
        "brand_id": brand_id,
        "total_lessons_learned": total_lessons,
        "human": {
            "source": "human",
            "lessons_learned": human_lessons,
            "with_memory": _summarize_voice_group([d for d in human_rows if d.used_memory]),
            "without_memory": _summarize_voice_group([d for d in human_rows if not d.used_memory]),
            "all": _summarize_voice_group(human_rows),
        },
        "simulated": {
            "source": "simulated_reviewer",
            "lessons_learned": sim_lessons,
            "with_memory": _summarize_voice_group([d for d in sim_rows if d.used_memory]),
            "without_memory": _summarize_voice_group([d for d in sim_rows if not d.used_memory]),
            "arm_a": _summarize_voice_group([d for d in sim_rows if d.experiment_arm == "A"]),
            "arm_b": _summarize_voice_group([d for d in sim_rows if d.experiment_arm == "B"]),
        },
    }
