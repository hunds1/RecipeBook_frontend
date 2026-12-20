"""Шаг 4 алгоритма анализа текста (ТЗ): определение противоречий (расхождения фактов)
для отсеивания при построении базы знаний.

Проверяем:
1. Температуры в рецепте: разные значения для выпечки/жарки -> предупреждение.
2. Время: сумма времени шагов заметно больше общего времени рецепта (если оно известно).
3. Ингредиенты: один продукт указан дважды с разными количествами -> предупреждение.
4. Количества: диапазон вида «7-8» и рядом другое значение для того же продукта.
5. Единицы: количество без единицы или единица без количества (не «по вкусу»).
6. Пересчёт порций: servings из заголовка («Продукты (на 3 порции)») расходится
   с указанным количеством порций.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass
class Contradiction:
    type: str
    message: str
    severity: str  # error | warning
    details: dict = field(default_factory=dict)


_NUM = r"\d+(?:[.,]\d+)?"
_RANGE = rf"{_NUM}\s*[-–—]\s*{_NUM}"
# Температура: «180 °C», «180 градусов», «180°С»; но НЕ «1 ст. л.» (буква «с» из «ст»)
_TEMP_RE = re.compile(
    rf"(?<![\w.,])({_RANGE}|{_NUM})\s*(?:°\s*(?:C|С)|(?:C|С)(?![А-Яа-яA-Za-z])|градус\w*)",
    re.IGNORECASE,
)
_TIME_RE = re.compile(
    rf"(?:около|примерно|приблизительно)?\s*({_RANGE}|{_NUM})\s*(мин\w*|минут\w*|час\w*|ч\b|сек\w*|с\b)",
    re.IGNORECASE,
)
_SERVINGS_HEAD_RE = re.compile(rf"на\s+({_NUM})\s+(?:порци\w*|человек\w*)", re.IGNORECASE)


def _to_minutes(num_str: str, unit: str) -> float:
    s = num_str.replace("–", "-").replace("—", "-").replace(",", ".")
    try:
        if "-" in s:
            parts = [p for p in s.split("-") if p.strip()]
            n = (float(parts[0]) + float(parts[-1])) / 2
        else:
            n = float(s)
    except ValueError:
        return 0.0
    u = unit.lower()
    if u.startswith("час") or u == "ч":
        return n * 60
    if u.startswith("сек") or u == "с":
        return n / 60
    return n  # минуты


def extract_temperatures(sentence: str) -> list[float]:
    out = []
    for m in _TEMP_RE.finditer(sentence):
        raw = m.group(1).replace(",", ".").replace("–", "-").replace("—", "-")
        try:
            parts = [float(p) for p in raw.split("-") if p.strip()]
            if parts:
                out.append(sum(parts) / len(parts))
        except ValueError:
            pass
    return out


def detect_contradictions(
    raw_text: str,
    ingredients: list[dict] | None = None,
    *,
    cooking_time: str | None = None,
    base_servings: int | None = None,
) -> list[Contradiction]:
    found: list[Contradiction] = []
    text = (raw_text or "").replace("\r\n", "\n")

    # --- 1. Температуры ---
    temps = extract_temperatures(text)
    if temps:
        unique = sorted(set(temps))
        # допустимый разброс ±
        if max(unique) - min(unique) > 40:
            found.append(Contradiction(
                type="TEMPERATURE_CONFLICT",
                message=f"В тексте указаны разные температуры: {', '.join(f'{t:g} °C' for t in unique)}",
                severity="warning",
                details={"temperatures": unique},
            ))

    # --- 2. Время шагов vs общее время рецепта ---
    total_time = 0.0
    for m in _TIME_RE.finditer(text):
        total_time += _to_minutes(m.group(1), m.group(2))
    overall = 0.0
    if cooking_time:
        for m in _TIME_RE.finditer(cooking_time):
            overall += _to_minutes(m.group(1), m.group(2))
    if overall > 0 and total_time > 0 and total_time > overall * 2.5 and total_time > 60:
        found.append(Contradiction(
            type="TIME_CONFLICT",
            message=(f"Суммарное время шагов ({total_time:g} мин) заметно больше "
                     f"указанного времени приготовления ({overall:g} мин)"),
            severity="warning",
            details={"steps_time_min": total_time, "recipe_time_min": overall},
        ))

    # --- 3/4. Дубли ингредиентов и разные количества ---
    if ingredients:
        by_name: dict[str, list[dict]] = {}
        for ing in ingredients:
            name = str(ing.get("name") or "").strip().lower().replace("ё", "е")
            if not name:
                continue
            by_name.setdefault(name, []).append(ing)
        for name, items in by_name.items():
            if len(items) > 1:
                qtys = {str(i.get("quantity")) for i in items}
                texts = {str(i.get("quantityText")) for i in items}
                if len(qtys) > 1 or len(texts) > 1:
                    found.append(Contradiction(
                        type="DUPLICATE_INGREDIENT",
                        message=f"Ингредиент «{name}» указан несколько раз с разным количеством",
                        severity="warning",
                        details={"ingredient": name, "items": items},
                    ))

    # --- 5. Количество без единицы / единица без количества ---
    if ingredients:
        for ing in ingredients:
            qty = ing.get("quantity")
            unit = str(ing.get("unit") or "").strip()
            qtext = str(ing.get("quantityText") or "").strip()
            name = ing.get("name")
            if qty is not None and not unit:
                found.append(Contradiction(
                    type="MISSING_UNIT",
                    message=f"У ингредиента «{name}» указано количество без единицы измерения",
                    severity="warning",
                    details={"ingredient": name, "quantity": qty},
                ))
            if qty is None and not qtext and unit and unit.lower() not in ("по вкусу", "по желанию"):
                found.append(Contradiction(
                    type="MISSING_QUANTITY",
                    message=f"У ингредиента «{name}» указана единица «{unit}» без количества",
                    severity="warning",
                    details={"ingredient": name, "unit": unit},
                ))

    # --- 6. Порции из заголовка vs поле baseServings ---
    head_match = _SERVINGS_HEAD_RE.search(text)
    if head_match and base_servings:
        try:
            head_val = float(head_match.group(1).replace(",", "."))
        except ValueError:
            head_val = None
        if head_val and abs(head_val - float(base_servings)) > 0.01:
            found.append(Contradiction(
                type="SERVINGS_CONFLICT",
                message=(f"В заголовке указано «на {head_match.group(1)} порции», "
                         f"а в поле рецепта — {base_servings}"),
                severity="warning",
                details={"header": head_val, "base_servings": base_servings},
            ))

    return found
