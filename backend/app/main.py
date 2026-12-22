"""Точка входа FastAPI-приложения."""
from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from .config import CORS_ORIGINS
from .db import SessionLocal, init_db
from .db_seed import ensure_seeded
from .routers import analyze, auth, parse, recipes, uploads


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    with SessionLocal() as db:
        ensure_seeded(db)
    yield


app = FastAPI(title="RecipeBook API", version="0.2.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _error(message: str, status_code: int) -> JSONResponse:
    # Контракт фронта: ошибки в виде {"message": "..."} (плюс detail — для совместимости).
    return JSONResponse(status_code=status_code, content={"message": message, "detail": message})


@app.exception_handler(StarletteHTTPException)
async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    detail = exc.detail if isinstance(exc.detail, str) else "Ошибка запроса"
    return _error(detail, exc.status_code)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    return _error("Некорректные данные запроса", 422)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    return _error("Внутренняя ошибка сервера", 500)


app.include_router(auth.router)
app.include_router(recipes.router)
app.include_router(uploads.router)
app.include_router(analyze.router)
app.include_router(parse.router)


@app.get("/api/health")
def health() -> dict:
    return {"status": "ok"}
