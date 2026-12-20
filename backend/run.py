"""Запуск бэкенда для `npm run dev`.

Сам создаёт .venv в backend/ и ставит зависимости при первом запуске,
затем запускает uvicorn. Кросс-платформенный (Windows/Linux/macOS).
"""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent
VENV_DIR = BACKEND_DIR / ".venv"
REQUIREMENTS = BACKEND_DIR / "requirements.txt"
HOST = os.environ.get("RECIPEBOOK_HOST", "127.0.0.1")
PORT = os.environ.get("RECIPEBOOK_PORT", "3000")


def venv_python() -> Path:
    if os.name == "nt":
        return VENV_DIR / "Scripts" / "python.exe"
    return VENV_DIR / "bin" / "python"


def ensure_venv() -> Path:
    py = venv_python()
    if not py.exists():
        print("[backend] Создаю виртуальное окружение .venv ...", flush=True)
        subprocess.check_call([sys.executable, "-m", "venv", str(VENV_DIR)])
        print("[backend] Устанавливаю зависимости (первый запуск может занять минуту)...", flush=True)
        subprocess.check_call([str(py), "-m", "pip", "install", "-q", "-r", str(REQUIREMENTS)])
    return py


def main() -> None:
    py = ensure_venv()
    cmd = [
        str(py),
        "-m",
        "uvicorn",
        "app.main:app",
        "--host",
        HOST,
        "--port",
        PORT,
        "--reload",
    ]
    print(f"[backend] http://{HOST}:{PORT}  (docs: http://{HOST}:{PORT}/docs)", flush=True)
    raise SystemExit(subprocess.call(cmd, cwd=str(BACKEND_DIR)))


if __name__ == "__main__":
    main()
