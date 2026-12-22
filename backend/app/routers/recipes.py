"""Роутер рецептов: список, деталь, создание, обновление, удаление."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, ConfigDict
from sqlalchemy.orm import Session, selectinload

from ..db import get_db
from ..models import CookingStep, Recipe, RecipeEntity, RecipeIngredient, User
from ..parser import extract_duration, extract_temperature, parse_raw_text
from ..schemas import recipe_to_dict
from ..analysis_persist import persist_analysis_for_recipe
from .auth import get_current_user

router = APIRouter(prefix="/api/recipes", tags=["recipes"])


def _with_children(query):
    return query.options(
        selectinload(Recipe.ingredients),
        selectinload(Recipe.steps),
        selectinload(Recipe.entities),
        selectinload(Recipe.relations),
        selectinload(Recipe.analysis_rules),
        selectinload(Recipe.analysis_conflicts),
    )


def _apply_ingredients(recipe: Recipe, ingredients: list[dict]) -> None:
    recipe.ingredients = [
        RecipeIngredient(
            position=idx,
            name=str(i.get("name") or "").strip(),
            quantity=_to_float(i.get("quantity")),
            unit=(str(i.get("unit")).strip() or None) if i.get("unit") not in (None, "") else None,
            quantity_text=(str(i.get("quantityText")).strip() or None)
            if i.get("quantityText") not in (None, "")
            else None,
        )
        for idx, i in enumerate(ingredients)
        if str(i.get("name") or "").strip()
    ]


def _apply_steps(recipe: Recipe, steps: list[dict]) -> None:
    out: list[CookingStep] = []
    for idx, s in enumerate(steps):
        instruction = str(s.get("instruction") or "").strip()
        if not instruction:
            continue
        out.append(
            CookingStep(
                step_number=int(s.get("stepNumber") or idx + 1),
                instruction=instruction,
                duration=(str(s.get("duration")).strip() or None)
                if s.get("duration") not in (None, "")
                else None,
                temperature=(str(s.get("temperature")).strip() or None)
                if s.get("temperature") not in (None, "")
                else None,
            )
        )
    recipe.steps = out


def _to_float(value) -> float | None:
    if value is None or value == "":
        return None
    try:
        return float(str(value).replace(",", "."))
    except (TypeError, ValueError):
        return None


def _ingredient_line(name: str, quantity: float | None, unit: str | None, quantity_text: str | None) -> str:
    """Собирает строку ингредиента для ingredientsText."""
    if quantity is None:
        qtext = quantity_text or (unit if unit and unit.lower() == "по вкусу" else None)
        return f"{name} — {qtext}" if qtext else name
    qty = f"{quantity:g}".replace(".", ",")
    return f"{name} — {qty} {unit}" if unit else f"{name} — {qty}"


class IngredientIn(BaseModel):
    name: str = ""
    quantity: float | None = None
    unit: str | None = None
    quantityText: str | None = None


class StepIn(BaseModel):
    instruction: str = ""
    duration: str | None = None
    temperature: str | None = None
    stepNumber: int | None = None


class RecipeCreateIn(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    # Фронт шлёт title; также поддерживаем name
    title: str | None = None
    name: str | None = None
    category: str | None = "Без категории"
    rawText: str = ""
    description: str | None = ""
    cookingTime: str | None = ""
    baseServings: int | None = 4
    image: str | None = None
    author: str | None = None
    # Структурированные поля из формы создания (если заполнены — используем их)
    ingredients: list[IngredientIn] | None = None
    steps: list[StepIn] | None = None


class RecipeUpdateIn(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    name: str | None = None
    category: str | None = None
    cookingTime: str | None = None
    baseServings: int | None = None
    image: str | None = None
    description: str | None = None
    rawText: str | None = None


@router.get("")
def list_recipes(
    search: str | None = Query(default=None),
    category: str | None = Query(default=None),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    query = db.query(Recipe)
    if category and category != "Все":
        query = query.filter(Recipe.category == category)

    recipes = _with_children(query).order_by(Recipe.id).all()

    # SQLite lower()/LIKE не понижают регистр кириллицы, поэтому ищем в Python
    # через casefold(): работает и для «борщ», и для «Борщ».
    if search:
        needle = search.strip().casefold()
        recipes = [
            r for r in recipes
            if needle in (r.name or "").casefold()
            or needle in (r.category or "").casefold()
        ]

    total = len(recipes)
    recipes = recipes[offset: offset + limit]
    return {"recipes": [recipe_to_dict(r) for r in recipes], "total": total}


@router.get("/categories")
def list_categories(db: Session = Depends(get_db)):
    rows = db.query(Recipe.category).distinct().all()
    categories = sorted({c[0] for c in rows if c[0]})
    return {"categories": categories}


@router.get("/{recipe_id}")
def get_recipe(recipe_id: int, db: Session = Depends(get_db)):
    recipe = _with_children(db.query(Recipe)).filter(Recipe.id == recipe_id).first()
    if recipe is None:
        raise HTTPException(status_code=404, detail="Рецепт не найден")
    return {"recipe": recipe_to_dict(recipe)}


@router.post("", status_code=201)
def create_recipe(
    payload: RecipeCreateIn,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    name = (payload.title or payload.name or "").strip()
    if not name:
        raise HTTPException(status_code=422, detail="Название рецепта обязательно")
    raw_text = (payload.rawText or "").strip()
    parsed = parse_raw_text(raw_text)

    # Структурированные поля формы имеют приоритет над разбором rawText
    struct_ing = payload.ingredients or []
    struct_steps = payload.steps or []
    has_struct_ing = any((i.name or "").strip() for i in struct_ing)
    has_struct_steps = any((s.instruction or "").strip() for s in struct_steps)

    if has_struct_ing:
        structured_ingredients = [
            {
                "name": i.name.strip(),
                "quantity": i.quantity,
                "unit": (i.unit or "").strip() or None,
                "quantityText": i.quantityText,
            }
            for i in struct_ing
            if (i.name or "").strip()
        ]
        ingredients_text = "\n".join(
            _ingredient_line(i["name"], i["quantity"], i["unit"], i["quantityText"])
            for i in structured_ingredients
        )
    else:
        structured_ingredients = [
            {"name": i.name, "quantity": i.quantity, "unit": i.unit, "quantityText": i.quantity_text}
            for i in parsed["ingredients"]
        ]
        ingredients_text = parsed["ingredientsText"]
        if not structured_ingredients and raw_text:
            ingredients_text = raw_text

    if has_struct_steps:
        structured_steps = [
            {
                "instruction": s.instruction.strip(),
                "stepNumber": idx + 1,
                "duration": (s.duration or "").strip() or extract_duration(s.instruction),
                "temperature": (s.temperature or "").strip() or extract_temperature(s.instruction),
            }
            for idx, s in enumerate(struct_steps)
            if (s.instruction or "").strip()
        ]
        preparation_text = "\n".join(
            f"{idx + 1}. {s['instruction']}" for idx, s in enumerate(structured_steps)
        )
    else:
        structured_steps = [
            {"instruction": s.instruction, "stepNumber": s.step_number,
             "duration": extract_duration(s.instruction),
             "temperature": extract_temperature(s.instruction)}
            for s in parsed["steps"]
        ]
        preparation_text = parsed["preparationText"]

    recipe = Recipe(
        name=name,
        category=(payload.category or "Без категории").strip() or "Без категории",
        description=(payload.description or "").strip(),
        cooking_time=(payload.cookingTime or "").strip(),
        base_servings=max(1, int(payload.baseServings or 4)),
        image=(payload.image or "") or None,
        status="user",
        author=user.username,
        author_id=user.id,
        raw_text=raw_text or None,
        ingredients_text=ingredients_text,
        preparation_text=preparation_text,
    )
    _apply_ingredients(recipe, structured_ingredients)
    _apply_steps(recipe, structured_steps)

    # Если сырой текст не передан, но есть структурированные поля — соберём rawText,
    # чтобы работал анализ текста (шаги 1–4 ТЗ).
    if not recipe.raw_text and (structured_ingredients or structured_steps):
        parts = [ingredients_text]
        if preparation_text:
            parts.append("Приготовление:\n" + preparation_text)
        recipe.raw_text = "\n\n".join(p for p in parts if p).strip() or None

    db.add(recipe)
    db.flush()  # получаем id до анализа

    # Анализ текста по ТЗ (шаги 2–4) + сохранение в БД
    persist_analysis_for_recipe(recipe)
    db.commit()
    db.refresh(recipe)

    return {"recipe": recipe_to_dict(_with_children(db.query(Recipe)).filter(Recipe.id == recipe.id).first())}


@router.put("/{recipe_id}")
def update_recipe(
    recipe_id: int,
    payload: RecipeUpdateIn,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    recipe = db.query(Recipe).filter(Recipe.id == recipe_id).first()
    if recipe is None:
        raise HTTPException(status_code=404, detail="Рецепт не найден")
    _ensure_can_edit(recipe, user)

    data = payload.model_dump(exclude_unset=True)
    if "name" in data and data["name"] is not None:
        name = data["name"].strip()
        if not name:
            raise HTTPException(status_code=422, detail="Название рецепта не может быть пустым")
        recipe.name = name
    if "category" in data and data["category"] is not None:
        recipe.category = data["category"].strip() or "Без категории"
    if "cookingTime" in data and data["cookingTime"] is not None:
        recipe.cooking_time = data["cookingTime"].strip()
    if "baseServings" in data and data["baseServings"] is not None:
        recipe.base_servings = max(1, int(data["baseServings"]))
    if "image" in data:
        recipe.image = (data["image"] or "") or None
    if "description" in data and data["description"] is not None:
        recipe.description = data["description"].strip()
    if "rawText" in data and data["rawText"] is not None:
        raw_text = data["rawText"].strip()
        recipe.raw_text = raw_text or None
        parsed = parse_raw_text(raw_text)
        recipe.ingredients_text = parsed["ingredientsText"] or raw_text
        recipe.preparation_text = parsed["preparationText"]
        _apply_ingredients(recipe, [
            {"name": i.name, "quantity": i.quantity, "unit": i.unit, "quantityText": i.quantity_text}
            for i in parsed["ingredients"]
        ])
        _apply_steps(recipe, [
            {"instruction": s.instruction, "stepNumber": s.step_number,
             "duration": extract_duration(s.instruction),
             "temperature": extract_temperature(s.instruction)}
            for s in parsed["steps"]
        ])

    db.commit()
    db.refresh(recipe)
    # Пересчёт анализа текста после изменения рецепта
    persist_analysis_for_recipe(recipe)
    db.commit()
    return {"recipe": recipe_to_dict(_with_children(db.query(Recipe)).filter(Recipe.id == recipe.id).first())}


@router.delete("/{recipe_id}")
def delete_recipe(
    recipe_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    recipe = db.query(Recipe).filter(Recipe.id == recipe_id).first()
    if recipe is None:
        raise HTTPException(status_code=404, detail="Рецепт не найден")
    _ensure_can_edit(recipe, user)
    db.delete(recipe)
    db.commit()
    return {"deleted": True}


def _ensure_can_edit(recipe: Recipe, user: User) -> None:
    """Редактировать/удалять может только автор. Рецепты из базы (status='db') не меняются."""
    if recipe.status == "db" and recipe.author_id is None:
        raise HTTPException(status_code=403, detail="Рецепты из базы нельзя изменять")
    if recipe.author_id != user.id:
        raise HTTPException(status_code=403, detail="Нет прав на изменение этого рецепта")
