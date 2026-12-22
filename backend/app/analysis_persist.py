"""Сохранение результатов анализа текста в БД (шаги 2–4 из ТЗ)."""
from __future__ import annotations

import json

from .analysis import analyze_text, entities_from_text
from .models import AnalysisConflict, AnalysisRule, Recipe, RecipeEntity


def persist_analysis(recipe: Recipe) -> None:
    """Пересчитывает анализ текста рецепта и сохраняет результаты в БД.

    Шаг 2 (сущности): для пользовательских рецептов пересчитываем автоматически
    (позиции — в пределах ingredientsText / preparationText). Для рецептов из Excel
    (status='db') оставляем ручную разметку аналитика.
    Шаг 3 (правила Если→То) и шаг 4 (противоречия) — пересчитываются всегда.
    """
    raw_text = recipe.raw_text or ""
    if not raw_text:
        return

    ingredients = [
        {
            "name": i.name,
            "quantity": i.quantity,
            "unit": i.unit,
            "quantityText": i.quantity_text,
        }
        for i in recipe.ingredients
    ]
    result = analyze_text(
        raw_text,
        recipe_id=recipe.id,
        ingredients=ingredients,
        cooking_time=recipe.cooking_time,
        base_servings=recipe.base_servings,
    )
    d = result.to_dict()

    # Шаг 2: сущности (автоматически, только для пользовательских рецептов)
    if recipe.status != "db":
        entity_dicts = entities_from_text(
            raw_text,
            recipe.ingredients_text or "",
            recipe.preparation_text or "",
            recipe_id=recipe.id,
            ingredients=ingredients,
        )
        recipe.entities = [
            RecipeEntity(
                entity_key=e["id"],
                fragment=e["fragment"],
                start=e["start"],
                end=e["end"],
                type=e["type"],
                normalized=e.get("normalized") or "",
                note=e.get("note"),
                part=e["part"],
            )
            for e in entity_dicts
        ]

    # Шаг 3: правила Если → То
    recipe.analysis_rules = [
        AnalysisRule(
            if_clause=r["if"],
            then_clause=r["then"],
            sentence=r.get("sentence", ""),
            marker=r.get("marker", ""),
            confidence=float(r.get("confidence", 0.6)),
        )
        for r in d["step3_conditions"]["rules"]
    ]

    # Шаг 4: противоречия
    recipe.analysis_conflicts = [
        AnalysisConflict(
            type=c["type"],
            message=c["message"],
            severity=c.get("severity", "warning"),
            details_json=json.dumps(c.get("details", {}), ensure_ascii=False),
        )
        for c in d["step4_conflicts"]["contradictions"]
    ]


def persist_analysis_for_recipe(recipe: Recipe) -> None:
    """Точка входа: сохраняет анализ (вызывается после изменения рецепта)."""
    persist_analysis(recipe)
