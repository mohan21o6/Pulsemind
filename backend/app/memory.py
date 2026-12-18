"""Hindsight persistent memory wrapper (one isolated bank per brand)."""

import asyncio
from typing import Any

import aiohttp
from hindsight_client import Hindsight
from hindsight_client_api.exceptions import ApiException

from app.config import get_settings


class MemoryError(RuntimeError):
    """Raised when a Hindsight memory operation fails."""


_client: Hindsight | None = None
_ensured_banks: set[str] = set()


def _bank_id(brand_id: str) -> str:
    """Return the Hindsight bank ID for a brand."""
    cleaned = brand_id.strip()
    if not cleaned:
        raise ValueError("brand_id must not be empty")
    return cleaned if cleaned.startswith("brand-") else f"brand-{cleaned}"


def get_hindsight_client() -> Hindsight:
    """Return a singleton Hindsight client configured from environment variables."""
    global _client
    if _client is not None:
        return _client

    settings = get_settings()
    if not settings.hindsight_base_url:
        raise MemoryError("HINDSIGHT_BASE_URL is not configured.")

    _client = Hindsight(
        base_url=settings.hindsight_base_url,
        api_key=settings.hindsight_api_key or None,
    )
    return _client


async def close_hindsight_client() -> None:
    """Close the singleton Hindsight client if initialized."""
    global _client
    if _client is not None:
        await _client.aclose()
        _client = None
        _ensured_banks.clear()


def _is_not_found(exc: Exception) -> bool:
    """Return True if an HTTP/API exception represents HTTP 404."""
    if isinstance(exc, ApiException) and exc.status == 404:
        return True
    if isinstance(exc, aiohttp.ClientResponseError) and exc.status == 404:
        return True
    return False


async def ensure_bank(brand_id: str) -> str:
    """Ensure the brand's Hindsight bank exists, creating it if missing."""
    bank_id = _bank_id(brand_id)
    if bank_id in _ensured_banks:
        return bank_id

    client = get_hindsight_client()
    try:
        await client.aget_bank_config(bank_id)
        _ensured_banks.add(bank_id)
        return bank_id
    except (ApiException, aiohttp.ClientResponseError) as exc:
        if not _is_not_found(exc):
            raise MemoryError(f"Failed to check Hindsight bank '{bank_id}': {exc}") from exc
    except aiohttp.ClientError as exc:
        raise MemoryError(
            f"Cannot reach Hindsight at {get_settings().hindsight_base_url}: {exc}"
        ) from exc

    try:
        await client.acreate_bank(
            bank_id=bank_id,
            name=f"PulseMind Brand {brand_id}",
        )
        _ensured_banks.add(bank_id)
        return bank_id
    except Exception as exc:
        raise MemoryError(f"Failed to create Hindsight bank '{bank_id}': {exc}") from exc


async def delete_bank(brand_id: str) -> bool:
    """Delete a brand's Hindsight bank if it exists. Returns True if deleted, False if already absent."""
    bank_id = _bank_id(brand_id)
    client = get_hindsight_client()
    try:
        await client.adelete_bank(bank_id)
        _ensured_banks.discard(bank_id)
        return True
    except (ApiException, aiohttp.ClientResponseError) as exc:
        if _is_not_found(exc):
            _ensured_banks.discard(bank_id)
            return False
        raise MemoryError(f"Failed to delete Hindsight bank '{bank_id}': {exc}") from exc
    except Exception as exc:
        raise MemoryError(f"Failed to delete Hindsight bank '{bank_id}': {exc}") from exc


def _is_transient_memory_error(exc: Exception) -> bool:
    if isinstance(exc, (aiohttp.ClientError, ConnectionResetError, TimeoutError, OSError)):
        return True
    if isinstance(exc, ApiException) and exc.status is not None and exc.status in (429, 500, 502, 503, 504):
        return True
    msg = str(exc).lower()
    return any(tok in msg for tok in ("10054", "connection", "forcibly closed", "timeout", "502", "503", "429"))


async def retain(
    brand_id: str,
    text: str,
    metadata: dict[str, Any] | None = None,
    *,
    timestamp: Any = None,
    context: str | None = None,
    document_id: str | None = None,
) -> dict[str, Any]:
    """Store a memory in the brand's Hindsight bank."""
    bank_id = await ensure_bank(brand_id)
    client = get_hindsight_client()

    # Hindsight SDK expects dict[str, str] for metadata values.
    clean_metadata = {str(k): str(v) for k, v in metadata.items()} if metadata else None

    for attempt in range(3):
        try:
            response = await client.aretain(
                bank_id=bank_id,
                content=text,
                timestamp=timestamp,
                context=context,
                document_id=document_id,
                metadata=clean_metadata,
            )
            return response.model_dump(mode="json")
        except Exception as exc:
            if attempt < 2 and _is_transient_memory_error(exc):
                await asyncio.sleep(1.0 * (attempt + 1))
                continue
            raise MemoryError(f"Hindsight retain failed for '{bank_id}': {exc}") from exc
    raise MemoryError(f"Hindsight retain failed for '{bank_id}'")


async def retain_batch(
    brand_id: str,
    items: list[dict[str, Any]],
    document_id: str | None = None,
) -> dict[str, Any]:
    """Store multiple memories in one batch in the brand's Hindsight bank."""
    if not items:
        return {"success": True, "bank_id": _bank_id(brand_id), "items_count": 0}

    bank_id = await ensure_bank(brand_id)
    client = get_hindsight_client()

    normalized_items: list[dict[str, Any]] = []
    for item in items:
        entry: dict[str, Any] = {"content": item["content"]}
        if item.get("timestamp") is not None:
            entry["timestamp"] = item["timestamp"]
        if item.get("context") is not None:
            entry["context"] = item["context"]
        if item.get("document_id") is not None:
            entry["document_id"] = item["document_id"]
        if item.get("metadata"):
            entry["metadata"] = {str(k): str(v) for k, v in item["metadata"].items()}
        normalized_items.append(entry)

    for attempt in range(3):
        try:
            response = await client.aretain_batch(
                bank_id=bank_id,
                items=normalized_items,
                document_id=document_id,
            )
            return response.model_dump(mode="json")
        except Exception as exc:
            if attempt < 2 and _is_transient_memory_error(exc):
                await asyncio.sleep(1.5 * (attempt + 1))
                continue
            raise MemoryError(f"Hindsight retain_batch failed for '{bank_id}': {exc}") from exc
    raise MemoryError(f"Hindsight retain_batch failed for '{bank_id}'")


async def recall(brand_id: str, query: str) -> list[dict[str, Any]]:
    """Retrieve raw matching memories from the brand's Hindsight bank."""
    bank_id = await ensure_bank(brand_id)
    client = get_hindsight_client()

    try:
        response = await client.arecall(bank_id=bank_id, query=query)
        return [item.model_dump(mode="json") for item in response.results]
    except Exception as exc:
        raise MemoryError(f"Hindsight recall failed for '{bank_id}': {exc}") from exc


async def reflect(brand_id: str, question: str) -> dict[str, Any]:
    """Synthesize an answer over the brand's Hindsight bank."""
    bank_id = await ensure_bank(brand_id)
    client = get_hindsight_client()

    try:
        response = await client.areflect(bank_id=bank_id, query=question)
        return response.model_dump(mode="json")
    except Exception as exc:
        raise MemoryError(f"Hindsight reflect failed for '{bank_id}': {exc}") from exc
