"""Ручной сидинг: python backend/seed.py (из корня проекта)."""
from __future__ import annotations

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BACKEND_DIR))

from app.db import SessionLocal, init_db  # noqa: E402
from app.db_seed import seed_demo_user, seed_recipes  # noqa: E402
from app.models import Recipe  # noqa: E402


def main() -> None:
    init_db()
    with SessionLocal() as session:
        seed_demo_user(session)
        added = seed_recipes(session)
        total = session.query(Recipe).count()
    print(f"Добавлено рецептов: {added}. Всего в БД: {total}.")


if __name__ == "__main__":
    main()
