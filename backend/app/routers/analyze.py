"""Эндпоинт анализа текста по ТЗ (4 шага алгоритма)."""
from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel

from ..analysis import analyze_text

router = APIRouter(prefix="/api", tags=["analyze"])


class AnalyzeIn(BaseModel):
    rawText: str = ""
    title: str | None = None
    baseServings: int | None = None
    cookingTime: str | None = None
    ingredients: list[dict] | None = None
    engine: str = "nlp"  # nlp (Natasha) | rule
    order: str | None = None  # "1234" | "2134" | "1324" | "4231" — эксперимент с очередностью


@router.post("/analyze")
def analyze(payload: AnalyzeIn):
    """Анализ текста рецепта: 4 шага (очистка, сущности, условия Если→То, противоречия)."""
    if payload.order:
        from ..analysis.order_experiment import run_order

        r = run_order(
            payload.rawText,
            payload.order,
            ingredients=payload.ingredients,
            cooking_time=payload.cookingTime,
            base_servings=payload.baseServings,
            engine=payload.engine,
        )
        return {
            "order": payload.order,
            "step1_clean": {"cleanedText": r.cleaned_text, "dropped": r.dropped},
            "step2_entities": {"entities": r.entities, "intents": r.intents},
            "step3_conditions": {"rules": r.rules},
            "step4_conflicts": {"contradictions": r.contradictions},
            "metrics": r.metrics,
        }

    result = analyze_text(
        payload.rawText,
        ingredients=payload.ingredients,
        cooking_time=payload.cookingTime,
        base_servings=payload.baseServings,
        engine=payload.engine,
    )
    return result.to_dict()
