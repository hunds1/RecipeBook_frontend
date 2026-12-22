"""Pydantic-схемы ответов API (контракт фронтенда, src/types/index.ts)."""
from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict


class RecipeIngredientOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    quantity: float | None = None
    unit: str | None = None
    quantityText: str | None = None


class CookingStepOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    stepNumber: int
    instruction: str
    duration: str | None = None
    temperature: str | None = None


class RecipeEntityOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    recipe_id: int
    fragment: str
    start: int
    end: int
    type: str
    normalized: str = ""
    note: str | None = None
    part: str


class RecipeOut(BaseModel):
    """Полное представление рецепта для единичного ответа и элементов списка."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str = ""
    baseServings: int = 4
    cookingTime: str = ""
    category: str = "Без категории"
    image: str | None = None
    source: str | None = None
    status: str = "db"
    notes: str | None = None
    author: str | None = None
    rawText: str | None = None
    ingredientsText: str = ""
    preparationText: str = ""
    entities: list[RecipeEntityOut] = []
    ingredients: list[RecipeIngredientOut] = []
    steps: list[CookingStepOut] = []


class RecipeListOut(BaseModel):
    recipes: list[RecipeOut]
    total: int


def recipe_to_dict(recipe: Any) -> dict:
    """ORM Recipe -> JSON по контракту фронтенда.

    Маппим snake_case из БД в camelCase контракта (baseServings, cookingTime,
    ingredientsText, preparationText, quantityText, stepNumber, recipe_id ...).
    """
    return {
        "id": recipe.id,
        "name": recipe.name,
        "description": recipe.description or "",
        "baseServings": recipe.base_servings,
        "cookingTime": recipe.cooking_time or "",
        "category": recipe.category or "Без категории",
        "image": recipe.image,
        "source": recipe.source,
        "status": recipe.status,
        "notes": recipe.notes,
        "author": recipe.author,
        "rawText": recipe.raw_text,
        "ingredientsText": recipe.ingredients_text or "",
        "preparationText": recipe.preparation_text or "",
        "entities": [
            {
                "id": e.entity_key or f"ent-{e.id}",
                "recipe_id": e.recipe_id,
                "fragment": e.fragment,
                "start": e.start,
                "end": e.end,
                "type": e.type,
                "normalized": e.normalized or "",
                "note": e.note or None,
                "part": e.part,
            }
            for e in recipe.entities
        ],
        "ingredients": [
            {
                "id": i.id,
                "name": i.name,
                "quantity": i.quantity,
                "unit": i.unit,
                "quantityText": i.quantity_text,
            }
            for i in recipe.ingredients
        ],
        "steps": [
            {
                "id": s.id,
                "stepNumber": s.step_number,
                "instruction": s.instruction,
                "duration": s.duration,
                "temperature": s.temperature,
            }
            for s in recipe.steps
        ],
        # Шаг 3 анализа текста (ТЗ): правила «Если → То»
        "analysisRules": [
            {
                "id": r.id,
                "if": r.if_clause,
                "then": r.then_clause,
                "sentence": r.sentence,
                "marker": r.marker,
                "confidence": r.confidence,
            }
            for r in getattr(recipe, "analysis_rules", [])
        ],
        # Шаг 4 анализа текста (ТЗ): найденные противоречия
        "analysisConflicts": [
            {
                "id": c.id,
                "type": c.type,
                "message": c.message,
                "severity": c.severity,
            }
            for c in getattr(recipe, "analysis_conflicts", [])
        ],
    }
