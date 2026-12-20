"""Пайплайн анализа текста рецепта по ТЗ (4 шага)."""
from __future__ import annotations

import re
from dataclasses import dataclass

from .step1_clean import drop_insignificant
from .step2_entities import Entity, Intent, extract_entities
from .step3_conditions import extract_conditions
from .step4_conflicts import detect_contradictions


@dataclass
class AnalysisResult:
    cleaned_text: str
    dropped: list[dict]
    entities: list[dict]
    intents: list[dict]
    rules: list[dict]
    contradictions: list[dict]

    def to_dict(self) -> dict:
        return {
            "step1_clean": {"cleanedText": self.cleaned_text, "dropped": self.dropped},
            "step2_entities": {"entities": self.entities, "intents": self.intents},
            "step3_conditions": {"rules": self.rules},
            "step4_conflicts": {"contradictions": self.contradictions},
        }


def _entity_to_dict(e: Entity) -> dict:
    return {
        "id": e.id,
        "recipe_id": e.recipe_id,
        "fragment": e.fragment,
        "start": e.start,
        "end": e.end,
        "type": e.type,
        "normalized": e.normalized,
        "note": e.note,
        "part": e.part,
    }


def entities_from_text_nlp(raw_text_cleaned: str, ingredients: list[dict] | None, recipe_id: int = 0) -> list[dict]:
    """Сущности по очищенному тексту (на случай, если шаг 2 идёт после шага 1)."""
    vocab = build_product_vocab(ingredients)
    out: list[dict] = []
    for part, text in split_parts(raw_text_cleaned).items():
        res = _extract_entities_auto(text, recipe_id, part, vocab)
        out.extend(_entity_to_dict(e) for e in res.entities)
    return out


def entities_from_text(
    raw_text: str,
    ingredients_text: str,
    preparation_text: str,
    *,
    recipe_id: int = 0,
    ingredients: list[dict] | None = None,
    product_vocab: set[str] | None = None,
    engine: str = "nlp",
) -> list[dict]:
    """Шаг 2: сущности для (ingredientsText, preparationText).

    Позиции start/end считаются в пределах соответствующего текста.
    """
    vocab = product_vocab or build_product_vocab(ingredients)
    out: list[dict] = []
    for part, text in (("ingredients", ingredients_text or ""), ("preparation", preparation_text or "")):
        if not text:
            continue
        if engine == "rule":
            res = extract_entities(text, recipe_id, part, vocab)
        else:
            res = _extract_entities_auto(text, recipe_id, part, vocab)
        out.extend(_entity_to_dict(e) for e in res.entities)
    return out


def build_product_vocab(ingredients: list[dict] | None) -> set[str]:
    """Словарь продуктов: базовый + названия ингредиентов рецепта (нормализованные)."""
    vocab = set(DEFAULT_PRODUCT_VOCAB)
    for ing in ingredients or []:
        name = str(ing.get("name") or "").strip().lower().replace("ё", "е")
        if not name:
            continue
        vocab.add(name)
        for word in name.replace(",", " ").replace("(", " ").replace(")", " ").split():
            if len(word) > 2:
                vocab.add(word)
    return vocab


def split_parts(raw_text: str) -> dict[str, str]:
    """Делит сырой текст на ингредиенты и приготовление (по заголовку «Приготовление»).

    Сначала нормализует склеенный текст (заголовки/шаги/ингредиенты в одной строке).
    """
    from ..parser import _split_inline

    lines = _split_inline((raw_text or "").replace("\r\n", "\n").replace("\r", "\n")).split("\n")
    split = len(lines)
    headers = ("приготовление", "способ приготовления", "технология", "инструкция", "шаги")
    for idx, line in enumerate(lines):
        if line.strip().lower().startswith(headers):
            split = idx
            break
    ing = "\n".join(lines[:split]).strip()
    prep_lines = [ln for ln in lines[split:] if not ln.strip().lower().startswith(headers)]
    prep = "\n".join(prep_lines).strip()
    out: dict[str, str] = {}
    if ing:
        out["ingredients"] = ing
    if prep:
        out["preparation"] = prep
    return out


def parse_ingredient_lines(ing_text: str) -> list[dict]:
    """Разбирает строки ингредиентов в {name, quantity, unit, quantityText}."""
    out: list[dict] = []
    for line in (ing_text or "").split("\n"):
        line = line.strip()
        if not line or line.lower().startswith(("продукты", "ингредиенты", "состав")):
            continue
        sep = None
        for cand in (" — ", " – ", " - ", "\t"):
            if cand in line:
                sep = cand
                break
        if sep:
            nm, rest = line.split(sep, 1)
        else:
            nm, rest = line, ""
        nm = nm.strip().strip(":—–-").strip()
        rest = rest.strip()
        if not nm:
            continue
        m = re.match(r"(\d+(?:[.,]\d+)?(?:\s*[-–—]\s*\d+(?:[.,]\d+)?)?)\s*(.*)$", rest)
        if m:
            qty_s, unit = m.group(1), m.group(2).strip()
            first = qty_s.replace("–", "-").replace("—", "-").split("-")[0].replace(",", ".")
            try:
                qty = float(first)
            except ValueError:
                qty = None
            is_range = any(ch in qty_s for ch in ("-", "–", "—"))
            out.append({
                "name": nm,
                "quantity": qty,
                "unit": unit or None,
                "quantityText": qty_s if is_range else None,
            })
        else:
            out.append({"name": nm, "quantity": None, "unit": rest or None, "quantityText": rest or None})
    return out


def _extract_entities_auto(text: str, recipe_id: int, part: str, vocab: set[str]):
    """Шаг 2: выбирает НС-модуль (Natasha), если он доступен, иначе rule-based."""
    try:
        from .step2_nlp import extract_entities_nlp

        return extract_entities_nlp(text, recipe_id, part, vocab)
    except Exception:
        return extract_entities(text, recipe_id, part, vocab)


def analyze_text(
    raw_text: str,
    *,
    recipe_id: int = 0,
    ingredients: list[dict] | None = None,
    cooking_time: str | None = None,
    base_servings: int | None = None,
    product_vocab: set[str] | None = None,
    engine: str = "nlp",
) -> AnalysisResult:
    """Выполняет 4 шага алгоритма из ТЗ.

    engine: "nlp" (Natasha, по умолчанию) | "rule" (словари + регулярки).
    """
    vocab = product_vocab or build_product_vocab(ingredients)
    parts = split_parts(raw_text or "")

    # Шаг 1: отбрасывание несущественного
    cleaned, dropped = drop_insignificant(raw_text or "")

    # Шаг 2: сущности и намерения (по частям: ингредиенты/приготовление)
    entities: list[Entity] = []
    intents: list[Intent] = []
    for part, text in parts.items():
        if engine == "rule":
            res = extract_entities(text, recipe_id, part, vocab)
        else:
            res = _extract_entities_auto(text, recipe_id, part, vocab)
        entities.extend(res.entities)
        intents.extend(res.intents)

    # Шаг 3: причинно-следственные связи (только полные правила «Если → То»)
    cond = extract_conditions(cleaned)
    rules = [
        {
            "if": r.if_clause,
            "then": r.then_clause,
            "sentence": r.sentence,
            "marker": r.marker,
            "confidence": r.confidence,
        }
        for r in cond.rules
        if r.if_clause and r.then_clause
    ]

    # Шаг 4: противоречия (ингредиенты переданные или распарсенные из текста)
    check_ingredients = ingredients if ingredients is not None else parse_ingredient_lines(parts.get("ingredients", ""))
    conflicts = detect_contradictions(
        raw_text or "",
        check_ingredients,
        cooking_time=cooking_time,
        base_servings=base_servings,
    )
    contradictions = [
        {"type": c.type, "message": c.message, "severity": c.severity, "details": c.details}
        for c in conflicts
    ]

    return AnalysisResult(
        cleaned_text=cleaned,
        dropped=[{"text": d.text, "reason": d.reason} for d in dropped],
        entities=[_entity_to_dict(e) for e in entities],
        intents=[
            {"text": i.text, "action": i.action, "normalized": i.normalized, "position": i.position}
            for i in intents
        ],
        rules=rules,
        contradictions=contradictions,
    )


# Базовый словарь продуктов (дополняется ингредиентами рецепта)
DEFAULT_PRODUCT_VOCAB = {
    "картофель", "картошка", "морковь", "лук", "помидор", "помидоры", "капуста",
    "молоко", "масло", "сливочное", "растительное", "соль", "сахар", "мука", "яйцо",
    "яйца", "вода", "мясо", "курица", "говядина", "свинина", "рыба", "рис", "гречка",
    "гречневая", "крупа", "сыр", "сметана", "творог", "макароны", "перец", "чеснок",
    "зелень", "укроп", "петрушка", "лавровый", "лист", "дрожжи", "свекла", "свёкла",
    "огурцы", "горошек", "кабачок", "баклажан", "грибы", "шампиньоны", "яблоко",
    "яблоки", "орехи", "корица", "сливки", "кетчуп", "майонез", "колбаса", "бекон",
    "хлеб", "сухари", "сало", "жир", "томатная", "паста", "уксус", "специи",
    "приправа", "соевый", "соус", "вино",
}
