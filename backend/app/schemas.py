"""Pydantic request/response schemas for PulseMind Phase 2 endpoints."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


class DraftResponse(BaseModel):
    draft_id: int
    comment_id: str
    brand_id: str
    draft_text: str
    why: str = ""
    memory_refs: list[int] = Field(default_factory=list)
    referenced_memories: list[str] = Field(default_factory=list)
    used_memory: bool
    memory_requested: bool
    memory_unavailable: bool
    memories_used: list[dict[str, Any]]
    voice_lessons_used: list[str] = Field(default_factory=list)
    voice_unavailable: bool = False
    model: str
    fallback_used: bool
    decided_by: str = "human"
    created_at: datetime


class CompareResponse(BaseModel):
    comment_id: str
    brand_id: str
    follower: dict[str, str]
    comment_text: str
    without_memory: DraftResponse
    with_memory: DraftResponse
    memories_used: list[dict[str, Any]]
    memory_unavailable: bool


class DecisionRequest(BaseModel):
    decision: Literal["approved", "edited", "rejected"]
    final_text: str | None = Field(default=None, max_length=2000)
    follower_reaction: Literal["positive", "neutral", "negative", "none"] = "none"

    @field_validator("final_text")
    @classmethod
    def normalize_final_text(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        return stripped if stripped else None


class DecisionResponse(BaseModel):
    draft_id: int
    comment_id: str
    brand_id: str
    decision: str
    final_text: str | None
    follower_reaction: str
    decided_at: datetime
    memory_retained: bool
    memory_unavailable: bool
    retained_fact: str | None = None
    edit_distance: float | None = None
    voice_lesson: str | None = None
    voice_lesson_category: str | None = None
    voice_lesson_applies_to: str | None = None
    voice_lesson_status: str | None = None
    diff_features: dict[str, Any] | None = None


class BrandOut(BaseModel):
    id: str
    name: str
    workspace_type: str
    tone: str
    approval_mode: str


class FollowerOut(BaseModel):
    id: str
    brand_id: str
    handle: str
    display_name: str


class CreateCommentRequest(BaseModel):
    follower_handle: str = Field(..., min_length=1, max_length=120)
    text: str = Field(..., min_length=1, max_length=2000)
    platform: str = Field(default="instagram", min_length=1, max_length=32)

    @field_validator("follower_handle", "text", "platform")
    @classmethod
    def strip_non_empty(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field must not be empty or whitespace.")
        return cleaned


class DemoResetRequest(BaseModel):
    confirm: bool = False


class ExperimentStartRequest(BaseModel):
    quick_mode: bool = False
    rounds: int | None = Field(default=None, ge=1, le=12)
    comments_per_round: int | None = Field(default=None, ge=1, le=10)
    delay_between_calls_s: float = Field(default=1.0, ge=0.0, le=10.0)
    consolidation_wait_s: float = Field(default=4.0, ge=0.0, le=30.0)
