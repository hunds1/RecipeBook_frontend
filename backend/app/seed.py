"""Разбор Excel-датасета аналитика (Recipes_v1.0.xlsx) в структуры для БД."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from openpyxl import load_workbook

from .config import EXCEL_PATH

CATEGORY_BY_RECIPE = {
    "R001": "Гарниры",
    "R002": "Вторые блюда",
    "R003": "Каши",
    "R004": "Салаты",
    "R005": "Каши",
    "R006": "Выпечка",
    "R007": "Выпечка",
    "R008": "Супы",
    "R009": "Супы",
    "R010": "Вторые блюда",
    "R011": "Паста",
    "R012": "Вторые блюда",
    "R013": "Вторые блюда",
    "R014": "Вторые блюда",
    "R015": "Вторые блюда",
    "R016": "Выпечка",
    "R017": "Вторые блюда",
    "R018": "Супы",
    "R019": "Выпечка",
    "R020": "Выпечка",
}

# Оценка времени приготовления (в датасете отдельного поля нет; берём по смыслу).
COOKING_TIME_BY_RECIPE = {
    "R001": "30 мин",
    "R002": "20 мин",
    "R003": "20 мин",
    "R004": "15 мин",
    "R005": "30 мин",
    "R006": "30 мин",
    "R007": "40 мин",
    "R008": "1 ч 10 мин",
    "R009": "3 ч 10 мин",
    "R010": "1 ч 30 мин",
    "R011": "25 мин",
    "R012": "25 мин",
    "R013": "1 ч",
    "R014": "50 мин",
    "R015": "40 мин",
    "R016": "1 ч",
    "R017": "50 мин",
    "R018": "40 мин",
    "R019": "2 ч",
    "R020": "2 ч 30 мин",
}

DEFAULT_SERVINGS = 4


@dataclass
class IngredientRow:
    name: str
    quantity: float | None
    unit: str | None
    quantity_text: str | None


@dataclass
class StepRow:
    step_number: int
    instruction: str


@dataclass
class EntityRow:
    entity_key: str
    fragment: str
    start: int
    end: int
    type: str
    normalized: str
    note: str | None
    part: str  # ingredients | preparation


@dataclass
class RelationRow:
    relation_key: str
    source_key: str
    relation_type: str
    target_key: str
    note: str | None


@dataclass
class RecipeRow:
    key: str  # R001
    name: str
    source: str | None
    base_servings: int
    category: str
    cooking_time: str
    notes: str | None
    ingredients_text: str
    preparation_text: str
    ingredients: list[IngredientRow] = field(default_factory=list)
    steps: list[StepRow] = field(default_factory=list)
    entities: list[EntityRow] = field(default_factory=list)
    relations: list[RelationRow] = field(default_factory=list)


def _rows(ws) -> list[tuple]:
    out = []
    for row in ws.iter_rows(values_only=True):
        out.append(tuple("" if c is None else c for c in row))
    return out


def _as_int(value, default: int) -> int:
    s = str(value).strip()
    if not s:
        return default
    try:
        return max(1, int(str(s).split("-")[0].split("–")[0].strip()))
    except ValueError:
        return default


def _parse_ingredients(text: str) -> list[IngredientRow]:
    rows: list[IngredientRow] = []
    for line in (text or "").replace("\r\n", "\n").split("\n"):
        line = line.strip()
        if not line:
            continue
        low = line.lower().replace("ё", "е")
        # Заголовки вида «Продукты (на 3 порции)», «Ингредиенты (5 порций)»
        if low.startswith("продукты") or low.startswith("ингредиенты") or low.startswith("состав"):
            continue
        if "\t" in line:
            parts = [p.strip() for p in line.split("\t")]
            name = parts[0]
            rest = " ".join(p for p in parts[1:] if p).strip()
        else:
            # «Молоко — 50 мл», «Мука - 0,8-1 кг», «Соль — по вкусу»
            sep = "—" if "—" in line else (" – " if " – " in line else None)
            if sep and sep in line:
                name, rest = [p.strip() for p in line.split(sep, 1)]
            elif " - " in line:
                name, rest = [p.strip() for p in line.split(" - ", 1)]
            else:
                name, rest = line, ""
        rows.append(_split_quantity(name, rest))
    return rows


def _split_quantity(name: str, rest: str) -> IngredientRow:
    """Разбирает «7-8 шт.» / «по вкусу» / «2 ст. ложки» в quantity/unit/quantityText."""
    rest = rest.strip()
    if not rest or rest.lower().replace("ё", "е") in ("по вкусу", "по желанию", "сколько уйдет", "по необходимости"):
        return IngredientRow(name=name, quantity=None, unit=rest or None,
                             quantity_text=rest or None)

    # «по вкусу», «щепотка», «немного» и т.п. — без числа
    num_part, _, unit_part = rest.partition(" ")
    num_part = num_part.strip()
    unit_part = unit_part.strip() or None
    low = num_part.lower().replace("ё", "е")

    if low in ("по", "немного", "щепотка", "сколько"):
        return IngredientRow(name=name, quantity=None, unit=rest, quantity_text=rest)

    # число или диапазон «7-8», «0,8-1», «1,5»
    norm = num_part.replace(",", ".")
    is_range = any(sep in norm for sep in ("-", "–", "—"))
    if is_range:
        lo = norm.replace("–", "-").replace("—", "-").split("-")[0].strip()
        try:
            qty = float(lo)
        except ValueError:
            return IngredientRow(name=name, quantity=None, unit=rest, quantity_text=rest)
        full_text = rest  # «7-8 шт.» — исходный диапазон целиком
        return IngredientRow(name=name, quantity=qty, unit=unit_part, quantity_text=full_text)

    try:
        qty = float(norm)
        return IngredientRow(name=name, quantity=qty, unit=unit_part, quantity_text=None)
    except ValueError:
        # Иногда «1 ст. ложка» пришло внутри name/rest нестандартно
        return IngredientRow(name=name, quantity=None, unit=rest, quantity_text=rest)


def _parse_steps(rows: list[tuple]) -> list[StepRow]:
    steps: list[StepRow] = []
    for row in rows:
        key, number, desc = row[0], str(row[2]).strip(), str(row[3]).strip()
        if not desc:
            continue
        # Вариант/номер: «Основной», «Основной / 1», «Шаг 1», «На пару»
        if "/" in number:
            tail = number.split("/")[-1].strip()
            try:
                step_no = int(tail)
            except ValueError:
                step_no = None
        else:
            digits = "".join(ch for ch in number if ch.isdigit())
            step_no = int(digits) if digits else None
        if step_no is None:
            step_no = len(steps) + 1
        steps.append(StepRow(step_number=step_no, instruction=desc))
    steps.sort(key=lambda s: s.step_number)
    return steps


def load_excel(path: Path | None = None) -> list[RecipeRow]:
    """Читает Excel и возвращает список рецептов с ингредиентами, шагами, сущностями."""
    path = path or EXCEL_PATH
    if not path.exists():
        raise FileNotFoundError(f"Excel-датасет не найден: {path}")

    wb = load_workbook(path, read_only=True, data_only=True)
    try:
        rec_rows = _rows(wb["Рецепты"])
        ent_rows = _rows(wb["Сущности"])
        step_rows = _rows(wb["Шаги приготовления"])
        rel_rows = _rows(wb["Связи"]) if "Связи" in wb.sheetnames else []
    finally:
        wb.close()

    # 1. Рецепты
    recipes: dict[str, RecipeRow] = {}
    for row in rec_rows[1:]:
        key = str(row[0]).strip()
        if not key:
            continue
        ingredients_text = str(row[3] or "")
        preparation_text = str(row[4] or "")
        recipes[key] = RecipeRow(
            key=key,
            name=str(row[1]).strip(),
            source=str(row[2]).strip() or None,
            base_servings=_as_int(row[5], DEFAULT_SERVINGS),
            category=CATEGORY_BY_RECIPE.get(key, "Без категории"),
            cooking_time=COOKING_TIME_BY_RECIPE.get(key, ""),
            notes=str(row[7]).strip() or None,
            ingredients_text=ingredients_text,
            preparation_text=preparation_text,
            ingredients=_parse_ingredients(ingredients_text),
        )

    # 2. Сущности
    for row in ent_rows[1:]:
        recipe_key = str(row[1]).strip()
        recipe = recipes.get(recipe_key)
        if recipe is None:
            continue
        part_raw = str(row[8]).strip().lower()
        part = "ingredients" if part_raw.startswith("ингредиент") else "preparation"
        try:
            start = int(row[3])
            end = int(row[4])
        except (TypeError, ValueError):
            continue
        recipe.entities.append(
            EntityRow(
                entity_key=str(row[0]).strip(),
                fragment=str(row[2]),
                start=start,
                end=end,
                type=str(row[5]).strip() or "OTHER",
                normalized=str(row[6] or "").strip(),
                note=str(row[7]).strip() or None,
                part=part,
            )
        )

    # 3. Шаги
    steps_by_key: dict[str, list[tuple]] = {}
    for row in step_rows[1:]:
        recipe_key = str(row[1]).strip()
        if recipe_key in recipes:
            steps_by_key.setdefault(recipe_key, []).append(row)

    for key, rows in steps_by_key.items():
        recipes[key].steps = _parse_steps(sorted(rows, key=lambda r: str(r[0])))

    # 4. Связи (ID связи, ID рецепта, Откуда, Тип отношения, Куда, Примечание)
    for row in rel_rows[1:]:
        recipe_key = str(row[1]).strip()
        recipe = recipes.get(recipe_key)
        if recipe is None:
            continue
        relation_key = str(row[0]).strip()
        if not relation_key:
            continue
        recipe.relations.append(
            RelationRow(
                relation_key=relation_key,
                source_key=str(row[2]).strip(),
                relation_type=str(row[3]).strip(),
                target_key=str(row[4]).strip(),
                note=str(row[5]).strip() or None if len(row) > 5 else None,
            )
        )

    return list(recipes.values())
