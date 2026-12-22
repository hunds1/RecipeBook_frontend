"""Эксперимент с очередностью шагов анализа (ТЗ: «очередностью надо поэкспериментировать»).

Реализованы варианты порядка 4 шагов:
- "1234" — базовый: очистка → сущности → условия → противоречия;
- "2134" — сущности по сырому тексту, затем очистка (влияет ли очистка на сущности?);
- "1324" — очистка → условия → сущности → противоречия;
- "4231" — сначала противоречия (на сыром тексте), потом очистка → сущности → условия.

Метрика сравнения на корпусе (разметка аналитика): количество сущностей, совпавших
с разметкой (precision/recall/F1), число правил и противоречий.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .pipeline import build_product_vocab, parse_ingredient_lines, split_parts
from .step1_clean import drop_insignificant
from .step2_entities import Entity, Intent
from .step3_conditions import extract_conditions
from .step4_conflicts import detect_contradictions

ORDERS = ["1234", "2134", "1324", "4231"]


@dataclass
class OrderResult:
    order: str
    cleaned_text: str = ""
    dropped: list[dict] = field(default_factory=list)
    entities: list[dict] = field(default_factory=list)
    intents: list[dict] = field(default_factory=list)
    rules: list[dict] = field(default_factory=list)
    contradictions: list[dict] = field(default_factory=list)
    metrics: dict = field(default_factory=dict)


def _apply_dropped_positions(res: OrderResult, cleaned: str, raw: str) -> dict[str, int]:
    """Оценивает, сколько распознанных сущностей пришлось на удалённый «шум».

    Сравнение идёт по позициям: entity в сыром тексте, диапазон которого попадает
    в удалённый фрагмент, считается «попавшим в шум».
    """
    removed = 0
    # грубый детектор: фрагмент сущности не содержится в очищенном тексте
    for e in res.entities:
        frag = e["fragment"]
        if frag and frag not in cleaned:
            removed += 1
    return {"entities_in_noise": removed}


def _extract(text: str, recipe_id: int, part: str, vocab: set[str], engine: str):
    if engine == "rule":
        from .step2_entities import extract_entities

        return extract_entities(text, recipe_id, part, vocab)
    from .step2_nlp import extract_entities_nlp

    return extract_entities_nlp(text, recipe_id, part, vocab)


def _entities_dict(e: Entity) -> dict:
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


def run_order(
    raw_text: str,
    order: str,
    *,
    recipe_id: int = 0,
    ingredients: list[dict] | None = None,
    cooking_time: str | None = None,
    base_servings: int | None = None,
    engine: str = "nlp",
) -> OrderResult:
    """Выполняет анализ в заданном порядке шагов (строка из цифр 1–4)."""
    res = OrderResult(order=order)
    vocab = build_product_vocab(ingredients)
    parts = split_parts(raw_text or "")

    def do_step1(src: str):
        cleaned, dropped = drop_insignificant(src)
        res.cleaned_text = cleaned
        res.dropped = [{"text": d.text, "reason": d.reason} for d in dropped]
        return cleaned

    def do_step2(src_parts: dict[str, str]):
        entities: list[Entity] = []
        intents: list[Intent] = []
        for part, text in src_parts.items():
            r = _extract(text, recipe_id, part, vocab, engine)
            entities.extend(r.entities)
            intents.extend(r.intents)
        res.entities = [_entities_dict(e) for e in entities]
        res.intents = [
            {"text": i.text, "action": i.action, "normalized": i.normalized, "position": i.position}
            for i in intents
        ]

    def do_step3(src: str):
        cond = extract_conditions(src)
        res.rules = [
            {"if": r.if_clause, "then": r.then_clause, "sentence": r.sentence,
             "marker": r.marker, "confidence": r.confidence}
            for r in cond.rules
            if r.if_clause and r.then_clause
        ]

    def do_step4(src: str):
        check_ingredients = ingredients if ingredients is not None else parse_ingredient_lines(parts.get("ingredients", ""))
        confs = detect_contradictions(src, check_ingredients, cooking_time=cooking_time, base_servings=base_servings)
        res.contradictions = [
            {"type": c.type, "message": c.message, "severity": c.severity, "details": c.details}
            for c in confs
        ]

    cleaned = raw_text or ""
    for idx, ch in enumerate(order):
        if ch == "1":
            cleaned = do_step1(cleaned)
        elif ch == "2":
            # сущности считаем по очищенному тексту, если шаг 1 уже был, иначе по сырому
            src_parts = (split_parts(cleaned) if "1" in order[:idx] else parts)
            do_step2(src_parts)
        elif ch == "3":
            do_step3(cleaned)
        elif ch == "4":
            do_step4(cleaned if "1" in order[:idx] else (raw_text or ""))

    # если шаг 2 шёл до очистки — часть сущностей могла «попасть» в удалённый шум
    res.metrics = _apply_dropped_positions(res, cleaned, raw_text or "")
    return res
