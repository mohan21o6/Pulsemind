"""Groq LLM client wrapper with retries and automatic fallback model switching."""

import asyncio
import logging
from typing import Any

from groq import (
    APIConnectionError,
    APIError,
    APIStatusError,
    APITimeoutError,
    AsyncGroq,
    AuthenticationError,
    BadRequestError,
    InternalServerError,
    RateLimitError,
)

from app.config import get_settings

logger = logging.getLogger(__name__)


class LLMError(RuntimeError):
    """Raised when both primary and fallback Groq calls fail."""


_RETRYABLE_ERRORS = (
    RateLimitError,
    APITimeoutError,
    APIConnectionError,
    InternalServerError,
)


def _is_tool_call_error(exc: BadRequestError) -> bool:
    """Detect Groq function/tool-calling validation errors (e.g. tool_use_failed)."""
    body = getattr(exc, "body", None)
    if isinstance(body, dict):
        err = body.get("error", {})
        if isinstance(err, dict) and err.get("code") == "tool_use_failed":
            return True
    return "tool_use_failed" in str(exc)


def _is_retryable_status(exc: APIStatusError) -> bool:
    """Return True for transient HTTP 429 or 5xx responses."""
    return exc.status_code == 429 or exc.status_code >= 500


_BACKUP_FALLBACK_MODELS = (
    "qwen/qwen3.8-27b",
    "openai/gpt-oss-20b",
    "allam-2-7b",
    "openai/gpt-oss-safeguard-20b",
)


def _is_daily_limit(exc: Exception) -> bool:
    msg = str(exc).lower()
    return "requests per day" in msg or "(rpd)" in msg


def _is_model_missing(exc: Exception) -> bool:
    msg = str(exc).lower()
    return "model_not_found" in msg or "does not exist" in msg


class GroqLLMClient:
    """Resilient Groq chat completion wrapper with retry and fallback model."""

    def __init__(
        self,
        max_retries: int = 2,
        base_backoff_seconds: float = 0.5,
        primary_model: str | None = None,
        fallback_models: list[str] | None = None,
    ) -> None:
        settings = get_settings()
        if not settings.groq_api_key:
            raise LLMError("GROQ_API_KEY is not configured.")
        self._client = AsyncGroq(api_key=settings.groq_api_key)
        self.primary_model = primary_model or settings.groq_model
        self.fallback_model = settings.groq_fallback_model
        self._extra_fallbacks = fallback_models if fallback_models is not None else list(_BACKUP_FALLBACK_MODELS)
        self.max_retries = max_retries
        self.base_backoff_seconds = base_backoff_seconds
        self.rate_limit_hits = 0
        self._skip_models: set[str] = set()

    async def _call_with_retry(self, model: str, **kwargs: Any) -> Any:
        """Run a completion on a single model, retrying transient errors."""
        request_kwargs = dict(kwargs)
        # Apply low reasoning effort for reasoning models (e.g., openai/gpt-oss-120b)
        # unless the caller explicitly specified reasoning_effort.
        if "reasoning_effort" not in request_kwargs and "gpt-oss" in model:
            request_kwargs["reasoning_effort"] = "low"

        last_exc: Exception | None = None
        for attempt in range(self.max_retries + 1):
            is_rate_limit = False
            try:
                return await self._client.chat.completions.create(model=model, **request_kwargs)
            except AuthenticationError:
                raise
            except BadRequestError as exc:
                # If a model rejects reasoning_effort, retry once without it.
                if "reasoning_effort" in request_kwargs and "reasoning_effort" in str(exc).lower():
                    request_kwargs.pop("reasoning_effort", None)
                    continue
                # Tool/function calling errors or invalid requests should not be retried on the same model.
                raise exc
            except RateLimitError as exc:
                self.rate_limit_hits += 1
                if _is_daily_limit(exc):
                    self._skip_models.add(model)
                    raise exc
                is_rate_limit = True
                last_exc = exc
            except _RETRYABLE_ERRORS as exc:
                last_exc = exc
            except APIStatusError as exc:
                if _is_model_missing(exc) or exc.status_code == 404:
                    self._skip_models.add(model)
                    raise
                if not _is_retryable_status(exc):
                    raise
                if exc.status_code == 429:
                    self.rate_limit_hits += 1
                    if _is_daily_limit(exc):
                        self._skip_models.add(model)
                        raise exc
                    is_rate_limit = True
                last_exc = exc

            if attempt < self.max_retries:
                delay = self.base_backoff_seconds * (2**attempt)
                if is_rate_limit:
                    delay = max(delay, 6.0 * (attempt + 1))
                await asyncio.sleep(delay)

        assert last_exc is not None
        raise last_exc

    async def chat_completion(
        self,
        messages: list[dict[str, Any]],
        *,
        tools: list[dict[str, Any]] | None = None,
        tool_choice: str | dict[str, Any] | None = None,
        temperature: float = 0.3,
        max_tokens: int | None = 2000,
        reasoning_effort: str | None = None,
    ) -> dict[str, Any]:
        """Generate a chat completion, falling back across configured models on failure, 429 RPD, tool errors, or empty text."""
        kwargs: dict[str, Any] = {
            "messages": messages,
            "temperature": temperature,
        }
        if tools is not None:
            kwargs["tools"] = tools
            if tool_choice is not None:
                kwargs["tool_choice"] = tool_choice
        if max_tokens is not None:
            kwargs["max_tokens"] = max_tokens
        if reasoning_effort is not None:
            kwargs["reasoning_effort"] = reasoning_effort

        candidates = [self.primary_model, self.fallback_model, *self._extra_fallbacks]
        models_to_try: list[str] = []
        for m in candidates:
            if m and m not in models_to_try and m not in self._skip_models:
                models_to_try.append(m)
        if not models_to_try:
            models_to_try = [m for m in candidates if m]

        errors: list[str] = []
        for idx, model in enumerate(models_to_try):
            try:
                response = await self._call_with_retry(model=model, **kwargs)
                choice = response.choices[0]
                content = choice.message.content or ""
                tool_calls = [
                    tc.model_dump() for tc in (choice.message.tool_calls or [])
                ]
                # If no tool calls were requested/returned and text is empty, fall back.
                if not tool_calls and not content.strip():
                    logger.warning("Groq model '%s' returned empty text; falling back.", model)
                    errors.append(f"{model}: returned empty text")
                    continue
                return {
                    "model": response.model or model,
                    "fallback_used": idx > 0,
                    "content": content,
                    "tool_calls": tool_calls,
                }
            except AuthenticationError as exc:
                raise LLMError(f"Groq authentication failed: {exc}") from exc
            except BadRequestError as exc:
                reason = "tool calling error" if _is_tool_call_error(exc) else "bad request"
                logger.warning("Groq model '%s' failed (%s): %s", model, reason, exc)
                errors.append(f"{model} ({reason}): {exc}")
            except (APIError, Exception) as exc:
                logger.warning("Groq model '%s' failed: %s", model, exc)
                errors.append(f"{model}: {exc}")

        raise LLMError("All Groq models failed: " + " | ".join(errors))

    async def check_reachable(self) -> dict[str, Any]:
        """Verify Groq API connectivity with a minimal completion request."""
        return await self.chat_completion(
            messages=[{"role": "user", "content": "Reply with OK."}],
            temperature=0.0,
            max_tokens=2000,
        )

    async def close(self) -> None:
        """Close the underlying AsyncGroq client."""
        await self._client.close()
