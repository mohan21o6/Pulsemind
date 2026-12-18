"""SQLAlchemy ORM models for PulseMind app data (brands, followers, comments, drafts)."""

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Brand(Base):
    """Tenant brand configuration."""

    __tablename__ = "brands"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    workspace_type: Mapped[str] = mapped_column(String(32), nullable=False)  # startup|agency|creator|enterprise
    tone: Mapped[str] = mapped_column(Text, nullable=False)
    approval_mode: Mapped[str] = mapped_column(String(16), nullable=False, default="manual")  # manual|auto

    followers: Mapped[list["Follower"]] = relationship(back_populates="brand", cascade="all, delete-orphan")
    comments: Mapped[list["Comment"]] = relationship(back_populates="brand", cascade="all, delete-orphan")
    drafts: Mapped[list["Draft"]] = relationship(back_populates="brand", cascade="all, delete-orphan")


class Follower(Base):
    """Social media follower belonging to a brand."""

    __tablename__ = "followers"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    brand_id: Mapped[str] = mapped_column(String(64), ForeignKey("brands.id"), index=True, nullable=False)
    handle: Mapped[str] = mapped_column(String(120), nullable=False)
    display_name: Mapped[str] = mapped_column(String(120), nullable=False)

    brand: Mapped["Brand"] = relationship(back_populates="followers")
    comments: Mapped[list["Comment"]] = relationship(back_populates="follower", cascade="all, delete-orphan")


class Comment(Base):
    """Inbound social comment or DM."""

    __tablename__ = "comments"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    brand_id: Mapped[str] = mapped_column(String(64), ForeignKey("brands.id"), index=True, nullable=False)
    follower_id: Mapped[str] = mapped_column(String(64), ForeignKey("followers.id"), index=True, nullable=False)
    platform: Mapped[str] = mapped_column(String(32), nullable=False)
    text: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    status: Mapped[str] = mapped_column(String(16), nullable=False, default="new")  # new|drafted|decided

    brand: Mapped["Brand"] = relationship(back_populates="comments")
    follower: Mapped["Follower"] = relationship(back_populates="comments")
    drafts: Mapped[list["Draft"]] = relationship(back_populates="comment", cascade="all, delete-orphan")


class Draft(Base):
    """Generated reply draft and its approval/learning decision."""

    __tablename__ = "drafts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    comment_id: Mapped[str] = mapped_column(String(64), ForeignKey("comments.id"), index=True, nullable=False)
    brand_id: Mapped[str] = mapped_column(String(64), ForeignKey("brands.id"), index=True, nullable=False)
    draft_text: Mapped[str] = mapped_column(Text, nullable=False)
    used_memory: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    memories_used: Mapped[list[dict[str, Any]]] = mapped_column(JSON, nullable=False, default=list)
    model: Mapped[str] = mapped_column(String(120), nullable=False)
    judge_model: Mapped[str | None] = mapped_column(String(120), nullable=True)
    why: Mapped[str] = mapped_column(Text, nullable=False, default="")
    memory_refs: Mapped[list[int]] = mapped_column(JSON, nullable=False, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    decision: Mapped[str] = mapped_column(String(16), nullable=False, default="pending")  # pending|approved|edited|rejected
    final_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    follower_reaction: Mapped[str | None] = mapped_column(String(16), nullable=True)  # positive|neutral|negative|none
    decided_by: Mapped[str] = mapped_column(String(32), nullable=False, default="human")  # human|simulated_reviewer
    experiment_run_id: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    experiment_arm: Mapped[str | None] = mapped_column(String(8), nullable=True)  # A|B
    edit_distance: Mapped[float | None] = mapped_column(nullable=True)
    voice_lesson: Mapped[str | None] = mapped_column(Text, nullable=True)
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    brand: Mapped["Brand"] = relationship(back_populates="drafts")
    comment: Mapped["Comment"] = relationship(back_populates="drafts")


class ExperimentRun(Base):
    """Persisted state and results for a simulated A/B learning experiment."""

    __tablename__ = "experiment_runs"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    brand_id: Mapped[str] = mapped_column(String(64), ForeignKey("brands.id"), index=True, nullable=False)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="queued")  # queued|running|completed|failed
    rounds: Mapped[int] = mapped_column(Integer, nullable=False, default=6)
    comments_per_round: Mapped[int] = mapped_column(Integer, nullable=False, default=5)
    current_round: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    progress_current: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    progress_total: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    results_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_utcnow, nullable=False)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
