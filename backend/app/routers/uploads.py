"""Загрузка изображений: файл сохраняется на диск, в БД пишется URL /api/uploads/..."""
from __future__ import annotations

import secrets
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse

from ..config import UPLOADS_DIR
from ..models import User
from .auth import get_current_user

router = APIRouter(prefix="/api/uploads", tags=["uploads"])

ALLOWED_EXT = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp"}
MAX_BYTES = 5 * 1024 * 1024  # 5 МБ


@router.post("/image")
async def upload_image(
    file: UploadFile = File(...),
    user: User = Depends(get_current_user),
):
    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_EXT:
        raise HTTPException(status_code=400, detail="Поддерживаются изображения: jpg, png, gif, webp, bmp")

    data = await file.read()
    if not data:
        raise HTTPException(status_code=400, detail="Пустой файл")
    if len(data) > MAX_BYTES:
        raise HTTPException(status_code=413, detail="Файл слишком большой (максимум 5 МБ)")

    UPLOADS_DIR.mkdir(parents=True, exist_ok=True)
    filename = f"{secrets.token_hex(12)}{ext}"
    (UPLOADS_DIR / filename).write_bytes(data)
    return {"url": f"/api/uploads/image/{filename}", "filename": filename}


@router.get("/image/{filename}")
def get_image(filename: str):
    # Защита от path traversal
    if "/" in filename or "\\" in filename or ".." in filename:
        raise HTTPException(status_code=400, detail="Некорректное имя файла")
    path = UPLOADS_DIR / filename
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Изображение не найдено")
    return FileResponse(path)
