"""Настройки приложения. Пути вычисляются относительно backend/."""
from __future__ import annotations

import os
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent.parent
PROJECT_DIR = BACKEND_DIR.parent

DATA_DIR = BACKEND_DIR / "data"
DB_PATH = Path(os.environ.get("RECIPEBOOK_DB", DATA_DIR / "recipebook.db"))
UPLOADS_DIR = DATA_DIR / "uploads"

# Excel-датасет аналитика (импортируется один раз при первом запуске)
EXCEL_PATH = PROJECT_DIR / "стартовая информация" / "Recipes_v1.0 .xlsx"

# Секрет для подписи JWT. Для прототипа можно переопределить переменной окружения.
JWT_SECRET = os.environ.get(
    "RECIPEBOOK_JWT_SECRET", "recipebook-dev-secret-change-me-in-production-32b"
)
JWT_ALGORITHM = "HS256"
JWT_EXPIRE_HOURS = 24 * 7

# Фронтенд в dev (Vite). Прод-домен задаётся через CORS_ORIGINS.
CORS_ORIGINS = [
    o.strip()
    for o in os.environ.get(
        "RECIPEBOOK_CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
    ).split(",")
    if o.strip()
]

# Демо-пользователь создаётся при первом сидинге.
DEMO_USERNAME = os.environ.get("RECIPEBOOK_DEMO_USER", "demo")
DEMO_PASSWORD = os.environ.get("RECIPEBOOK_DEMO_PASSWORD", "demo123")
