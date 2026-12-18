"""FastAPI application entrypoint for PulseMind."""

from contextlib import asynccontextmanager
import uuid
from typing import Any

from fastapi import Body, Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import experiment, memory, services, voice
from app.config import get_settings
from app.db import SessionLocal, get_db, init_db
from app.models import Brand
from app.schemas import (
    BrandOut,
    CompareResponse,
    CreateCommentRequest,
    DecisionRequest,
    DecisionResponse,
    DemoResetRequest,
    DraftResponse,
    ExperimentStartRequest,
    FollowerOut,
)
from app.seed_data import seed_synthetic_data


@asynccontextmanager
async def lifespan(_: FastAPI):
    """Manage application startup and shutdown resources."""
    init_db()
    # On empty SQLite DB (e.g., fresh Render disk), seed demo tables idempotently.
    # Never auto-run Hindsight backfill at startup.
    with SessionLocal() as db:
        has_brand = db.execute(select(Brand.id).limit(1)).first()
        if has_brand is None:
            seed_synthetic_data(db)
    yield
    await memory.close_hindsight_client()


app = FastAPI(
    title="PulseMind API",
    description="Social media engagement agent with persistent Hindsight memory.",
    version="0.1.0",
    lifespan=lifespan,
)

_allowed_origins = [
    origin.strip()
    for origin in get_settings().allowed_origins.split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health() -> dict[str, Any]:
    """Return service status and non-secret runtime configuration."""
    settings = get_settings()
    return {
        "status": "ok",
        "service": "pulsemind-backend",
        "hindsight_base_url": settings.hindsight_base_url,
        "groq_model": settings.groq_model,
        "groq_fallback_model": settings.groq_fallback_model,
    }


@app.post("/dev/memory-test")
async def dev_memory_test() -> dict[str, Any]:
    """Retain 3 sample facts about a follower for brand 'demo-a' and recall them."""
    brand_id = "demo-a"
    sample_facts = [
        {
            "text": "Ravi complained about size M running small in October.",
            "metadata": {"follower": "Ravi", "channel": "instagram_comment", "month": "October"},
        },
        {
            "text": "Ravi prefers size exchanges over refunds when an item fits tight.",
            "metadata": {"follower": "Ravi", "channel": "instagram_dm", "preference": "exchange"},
        },
        {
            "text": "Ravi is a repeat customer who praised the Navy Linen Shirt fabric quality.",
            "metadata": {"follower": "Ravi", "channel": "instagram_comment", "sentiment": "positive"},
        },
    ]
    query = "What do we know about Ravi?"

    try:
        retained = [
            await memory.retain(brand_id=brand_id, text=fact["text"], metadata=fact["metadata"])
            for fact in sample_facts
        ]
        memories = await memory.recall(brand_id=brand_id, query=query)
    except memory.MemoryError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return {
        "brand_id": brand_id,
        "bank_id": f"brand-{brand_id}",
        "query": query,
        "retained_count": len(retained),
        "memories": memories,
    }


@app.post("/dev/isolation-test")
async def dev_isolation_test() -> dict[str, Any]:
    """Retain a unique fact in 'demo-a' and recall it in both 'demo-a' and 'demo-b'."""
    marker = uuid.uuid4().hex[:8]
    fact = f"Meera requested plastic-free vegan packaging for VIP order #{marker}."
    query = f"What packaging did Meera request for order #{marker}?"

    try:
        await memory.retain(
            brand_id="demo-a",
            text=fact,
            metadata={"follower": "Meera", "order_marker": marker},
        )
        demo_a_results = await memory.recall(brand_id="demo-a", query=query)
        demo_b_results = await memory.recall(brand_id="demo-b", query=query)
    except memory.MemoryError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return {
        "fact_retained_in": "brand-demo-a",
        "fact": fact,
        "query": query,
        "demo_a_results": demo_a_results,
        "demo_b_results": demo_b_results,
        "isolated": len(demo_a_results) > 0 and len(demo_b_results) == 0,
    }


@app.post("/brands/{brand_id}/memory/backfill")
async def backfill_memory(brand_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Retain a brand's historical voice, interactions, and outcomes into Hindsight."""
    return await services.backfill_brand_memory(db, brand_id)


@app.post("/comments/{comment_id}/draft", response_model=DraftResponse)
async def draft_reply(
    comment_id: str,
    use_memory: bool = Query(default=True),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Draft a reply for a comment with or without Hindsight memory."""
    return await services.generate_draft(db, comment_id, use_memory=use_memory)


@app.post("/comments/{comment_id}/compare", response_model=CompareResponse)
async def compare_comment_drafts(
    comment_id: str,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Generate side-by-side drafts without memory and with memory."""
    return await services.compare_drafts(db, comment_id)


@app.post("/drafts/{draft_id}/decision", response_model=DecisionResponse)
async def decide_draft(
    draft_id: int,
    payload: DecisionRequest,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Save a draft approval/edit/rejection decision and retain the outcome into Hindsight."""
    return await services.record_decision(db, draft_id, payload)


@app.get("/brands/{brand_id}/ledger/stats")
def ledger_stats(brand_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Return chronological learning-curve batches and memory vs non-memory stats."""
    return services.get_ledger_stats(db, brand_id)


@app.get("/brands/{brand_id}/inbox")
def brand_inbox(brand_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Return all comments for a brand with follower metadata and latest draft."""
    return services.get_brand_inbox(db, brand_id)


@app.get("/brands/{brand_id}/voice/stats")
def brand_voice_stats(brand_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Return edit rate, avg edit distance per batch of 5, and total voice lessons learned."""
    return voice.get_voice_stats(db, brand_id)


@app.get("/brands/{brand_id}/voice/lessons")
async def brand_voice_lessons(brand_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Return stored voice lessons recalled from Hindsight for a brand."""
    services._get_brand_or_404(db, brand_id)
    return await voice.get_brand_voice_lessons(brand_id)


@app.get("/brands", response_model=list[BrandOut])
def get_brands(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    """List configured brands."""
    return services.list_brands(db)


@app.get("/brands/{brand_id}/followers", response_model=list[FollowerOut])
def get_brand_followers(brand_id: str, db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    """List followers belonging to a brand."""
    return services.list_followers(db, brand_id)


@app.post("/brands/{brand_id}/comments", status_code=201)
def add_brand_comment(
    brand_id: str,
    payload: CreateCommentRequest,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Create a new live comment for a follower handle in a brand."""
    return services.create_live_comment(db, brand_id, payload)


@app.get("/brands/{brand_id}/memory/search")
async def search_brand_memory(
    brand_id: str,
    q: str = Query(..., min_length=1),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Search Hindsight memories for a single brand."""
    return await services.search_brand_memory(db, brand_id, q)


@app.post("/dev/demo-reset")
async def demo_reset(
    payload: DemoResetRequest,
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Delete and recreate demo Hindsight banks, reseed SQLite, and backfill (requires confirm=true)."""
    if not payload.confirm:
        raise HTTPException(
            status_code=400,
            detail="Demo reset requires confirm=true in request body.",
        )
    return await services.reset_demo_data(db)


@app.post("/brands/{brand_id}/experiment/start")
async def start_brand_experiment(
    brand_id: str,
    payload: ExperimentStartRequest | None = Body(default=None),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Start a background simulated A/B learning experiment for a brand."""
    config = payload or ExperimentStartRequest()
    return experiment.start_experiment(db, brand_id, config)


@app.get("/experiment/latest")
def get_latest_experiment(
    brand_id: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Return the latest completed/saved simulated experiment result without rerunning."""
    return experiment.get_latest_experiment(db, brand_id=brand_id)


@app.get("/experiment/{run_id}")
def get_experiment(run_id: str, db: Session = Depends(get_db)) -> dict[str, Any]:
    """Return status, progress, and results of a simulated A/B experiment run."""
    return experiment.get_experiment_status(db, run_id)
