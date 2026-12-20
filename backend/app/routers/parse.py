"""Эндпоинт «Разобрать текст»: сырой текст → ингредиенты и шаги (для предзаполнения формы).

Перед разбором применяется шаг 1 анализа (отбрасывание несущественного:
реклама, «Приятного аппетита!», ссылки), чтобы шум не попадал в шаги/ингредиенты.
"""
from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from ..analysis.step1_clean import drop_insignificant
from ..parser import extract_duration, extract_temperature, parse_raw_text

router = APIRouter(prefix="/api", tags=["parse"])


class ParseIn(BaseModel):
    rawText: str = ""


@router.post("/parse")
def parse_text(payload: ParseIn):
    """Разбирает сырой текст рецепта на ингредиенты и шаги.

    Сначала отбрасывается несущественная информация (шаг 1 ТЗ).
    Формат ответа совпадает с полями формы.
    """
    cleaned, dropped = drop_insignificant(payload.rawText or "")
    parsed = parse_raw_text(cleaned)

    ingredients = [
        {
            "name": i.name,
            "quantity": i.quantity,
            "unit": i.unit or "",
        }
        for i in parsed["ingredients"]
    ]
    steps = [
        {
            "instruction": s.instruction,
            "duration": extract_duration(s.instruction),
            "temperature": extract_temperature(s.instruction),
        }
        for s in parsed["steps"]
    ]

    return {
        "ingredients": ingredients,
        "steps": steps,
        "ingredientsText": parsed["ingredientsText"],
        "preparationText": parsed["preparationText"],
        "cleanedText": cleaned,
        "dropped": [{"text": d.text, "reason": d.reason} for d in dropped],
    }
