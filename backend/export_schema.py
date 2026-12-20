"""Генерация SQL-скрипта структуры БД (schema.sql) из текущей базы SQLite."""
from __future__ import annotations

import sqlite3
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent
DB_PATH = BACKEND_DIR / "data" / "recipebook.db"
OUT = BACKEND_DIR / "schema.sql"

HEADER = """-- ============================================================
--  Книга рецептов блюд — структура базы данных (SQLite)
--  Сгенерировано из backend/data/recipebook.db (SQLAlchemy-модели).
--  СУБД: SQLite 3.  Применение: sqlite3 recipebook.db < schema.sql
-- ============================================================

PRAGMA foreign_keys = ON;

"""


def main() -> None:
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute(
        "SELECT type, name, sql FROM sqlite_master "
        "WHERE sql IS NOT NULL AND name NOT LIKE 'sqlite_%' "
        "ORDER BY CASE type WHEN 'table' THEN 0 ELSE 1 END, name"
    ).fetchall()

    tables = [r for r in rows if r[0] == "table"]
    indexes = [r for r in rows if r[0] == "index"]

    parts = [HEADER]
    for _, name, sql in tables:
        parts.append(f"-- Таблица: {name}\n{sql};\n\n")
    parts.append("-- Индексы\n")
    for _, name, sql in indexes:
        parts.append(f"{sql};\n")

    OUT.write_text("".join(parts), encoding="utf-8")
    print(f"Готово: {OUT} ({len(tables)} таблиц, {len(indexes)} индексов)")


if __name__ == "__main__":
    sys.exit(main())
