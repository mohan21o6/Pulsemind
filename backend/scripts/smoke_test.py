"""Phase 1 smoke test for PulseMind backend (health, Hindsight memory, isolation, Groq)."""

import asyncio
import os
import sys
from pathlib import Path

import httpx

# Allow running from either pulsemind/ or pulsemind/backend/
BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.llm import GroqLLMClient, LLMError  # noqa: E402

API_BASE_URL = os.getenv("PULSEMIND_API_URL", "http://127.0.0.1:8000").rstrip("/")


def _print_result(name: str, passed: bool, detail: str = "") -> None:
    status = "PASS" if passed else "FAIL"
    suffix = f" - {detail}" if detail else ""
    print(f"[{status}] {name}{suffix}")


async def check_groq() -> tuple[bool, str]:
    """Verify Groq API reachability using app.llm.GroqLLMClient."""
    client: GroqLLMClient | None = None
    try:
        client = GroqLLMClient()
        res = await client.check_reachable()
        model = res.get("model", "unknown")
        content = (res.get("content") or "").strip()
        fallback = res.get("fallback_used", False)
        return True, f"model={model}, fallback_used={fallback}, reply={content!r}"
    except LLMError as exc:
        return False, str(exc)
    except Exception as exc:
        return False, f"Unexpected error: {exc}"
    finally:
        if client is not None:
            await client.close()


async def main() -> int:
    results: list[bool] = []

    async with httpx.AsyncClient(base_url=API_BASE_URL, timeout=120.0) as http:
        # 1. health
        try:
            resp = await http.get("/health")
            data = resp.json()
            ok = resp.status_code == 200 and data.get("status") == "ok"
            _print_result("health", ok, f"status={resp.status_code}, body={data}")
            results.append(ok)
        except Exception as exc:
            _print_result("health", False, str(exc))
            results.append(False)

        # 2. retain+recall
        try:
            resp = await http.post("/dev/memory-test")
            data = resp.json() if resp.headers.get("content-type", "").startswith("application/json") else resp.text
            ok = (
                resp.status_code == 200
                and isinstance(data, dict)
                and len(data.get("memories", [])) > 0
            )
            detail = (
                f"recalled={len(data.get('memories', []))}, first={data['memories'][0].get('text')!r}"
                if ok
                else f"status={resp.status_code}, body={data}"
            )
            _print_result("retain+recall", ok, detail)
            results.append(ok)
        except Exception as exc:
            _print_result("retain+recall", False, str(exc))
            results.append(False)

        # 3. isolation
        try:
            resp = await http.post("/dev/isolation-test")
            data = resp.json() if resp.headers.get("content-type", "").startswith("application/json") else resp.text
            ok = (
                resp.status_code == 200
                and isinstance(data, dict)
                and bool(data.get("isolated"))
            )
            detail = (
                f"demo_a={len(data.get('demo_a_results', []))}, demo_b={len(data.get('demo_b_results', []))}"
                if isinstance(data, dict) and resp.status_code == 200
                else f"status={resp.status_code}, body={data}"
            )
            _print_result("isolation", ok, detail)
            results.append(ok)
        except Exception as exc:
            _print_result("isolation", False, str(exc))
            results.append(False)

    # 4. Groq reachable
    groq_ok, groq_detail = await check_groq()
    _print_result("Groq reachable", groq_ok, groq_detail)
    results.append(groq_ok)

    return 0 if all(results) else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
