"""[SYNTHETIC DATA] Idempotent CLI script to seed UrbanThread and BrewBox into SQLite."""

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.db import SessionLocal, init_db  # noqa: E402
from app.seed_data import seed_synthetic_data  # noqa: E402


def main() -> int:
    init_db()
    with SessionLocal() as db:
        summary = seed_synthetic_data(db)
    print(f"[SYNTHETIC SEED COMPLETE] {summary}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
