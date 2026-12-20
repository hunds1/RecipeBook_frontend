"""Парсер сырого текста рецепта: текст → ингредиенты и шаги.

Поддерживает:
- многострочный формат (строка = ингредиент, нумерованные шаги);
- склеенный формат в одну строку («Приготовление: 1. ... 2. ...»);
- заголовок «Приготовление:» как в отдельной строке, так и внутри строки;
- смешанный формат (заголовок и текст в одной строке).
"""
from __future__ import annotations

import re

from .seed import IngredientRow, StepRow, _split_quantity

# Заголовки блока шагов
_STEP_HEADERS = ("приготовление", "способ приготовления", "технология", "инструкция", "шаги")
_STEP_HEADER_RE = re.compile(
    r"^\s*(?:приготовление|способ приготовления|технология|инструкция|шаги)\s*:?\s*$", re.I
)
# Заголовок «Приготовление:» в начале строки (может быть и с текстом дальше)
_HEADER_START_RE = re.compile(
    r"^\s*(?:приготовление|способ приготовления|технология|инструкция|шаги)\s*:?\s*", re.I
)
# Заголовки блока ингредиентов
_ING_HEADERS = ("продукты", "ингредиенты", "состав")
_ING_HEADER_RE = re.compile(r"^\s*(?:продукты|ингредиенты|состав)\b.*:?\s*$", re.I)
# Строка с заголовком «Продукты (на 3 порции)» — убираем из ingredientsText
_SERVINGS_IN_HEADER_RE = re.compile(r"^.*\(\s*на\s+.*\)\s*$", re.I)

_NUMBERED_RE = re.compile(r"^\s*(\d+)[.)]\s+(.*)$")
# Нумерованный шаг внутри строки: «… 1. … 2. …»
_NUMBERED_INLINE_RE = re.compile(r"(?<![\d.,])(\d+)[.)]\s+")

_DURATION_RE = re.compile(
    r"(около|примерно|приблизительно)?\s*(\d+(?:[.,]\d+)?(?:\s*[-–—]\s*\d+(?:[.,]\d+)?)?)\s*"
    r"(мин\w*|минут\w*|час\w*|ч\b|сек\w*|с\b)",
    re.I,
)
_TEMPERATURE_RE = re.compile(
    r"(?<![\w.,])(\d{2,3})\s*(?:°\s*)?(?:C|С|градус\w*)", re.I
)


def extract_duration(text: str) -> str | None:
    m = _DURATION_RE.search(text or "")
    if not m:
        return None
    prefix = (m.group(1) or "").strip()
    value = f"{m.group(2).strip()} {m.group(3).strip()}"
    return f"{prefix} {value}".strip() if prefix else value


def extract_temperature(text: str) -> str | None:
    m = _TEMPERATURE_RE.search(text or "")
    if not m:
        return None
    return f"{m.group(1)} °C"


def _clean_line(line: str) -> str:
    return line.strip().strip("•·*-\u2022").strip()


def _is_ing_header(s: str) -> bool:
    low = s.lower()
    for h in _ING_HEADERS:
        if low.startswith(h):
            # строка-заголовок: «Продукты», «Продукты (на 3 порции)», «Ингредиенты:»
            rest = s[len(h):].strip()
            if not rest or rest.startswith("(") or rest.startswith(":"):
                return True
    return False


def _is_step_header(s: str) -> bool:
    return bool(_STEP_HEADER_RE.match(s)) or bool(_HEADER_START_RE.match(s))


def _split_inline(text: str) -> str:
    """Превращает склеенный текст в многострочный.

    Вставляет переносы перед:
    - заголовком «Приготовление» (если он не в начале строки);
    - нумерованными шагами «1.», «2.» (в том же предложении);
    - новыми ингредиентами «Название — число» внутри строки («… мл Мука — 200 г»);
    - ингредиентами, разделёнными точкой с запятой.
    """
    if not text:
        return text
    # 1. Заголовок «Приготовление» в середине строки
    text = re.sub(
        r"(?<!\n)\s*(?=(?:приготовление|способ приготовления|технология|инструкция|шаги)\s*:)",
        "\n",
        text,
        flags=re.I,
    )
    # 2. Нумерованные шаги внутри строки: «… 1. … 2. …»
    text = _NUMBERED_INLINE_RE.sub(lambda m: "\n" + m.group(0), text)
    # 3. Ингредиенты, разделённые точкой с запятой: «Молоко — 500 мл; Мука — 200 г»
    text = re.sub(r";\s*", "\n", text)
    # 4. Новый ингредиент в той же строке: «… 500 мл Мука — 200 г» →
    #    перенос перед «Слово(а) — число». Заголовок «Продукты (на 2 порции)»
    #    тоже отделяем: «Продукты (на 2 порции) Молоко — 500 мл».
    text = re.sub(
        r"(?<=[^\n])\s+(?=[А-ЯЁA-Z][А-Яа-яЁёA-Za-z().\- ]{0,40}\s[—–-]\s*(?:\d|по\s|немного|щепотка|сколько))",
        "\n",
        text,
    )
    # 5. Заголовок блока ингредиентов в начале строки — отделить, если после него текст
    text = re.sub(
        r"^(\s*(?:продукты|ингредиенты|состав)\s*(?:\([^)]*\))?)\s+(?=\S)",
        r"\1\n",
        text,
        flags=re.I | re.M,
    )
    return text


def parse_raw_text(raw_text: str) -> dict:
    """Разбирает сырой текст на ингредиенты и шаги.

    Возвращает: ingredients, steps, ingredientsText, preparationText.
    """
    text = (raw_text or "").replace("\r\n", "\n").replace("\r", "\n").strip()
    if not text:
        return {"ingredients": [], "steps": [], "ingredientsText": "", "preparationText": ""}

    text = _split_inline(text)
    lines = text.split("\n")

    # Найти границу блока шагов: заголовок «Приготовление» или первая нумерованная строка
    split_idx = len(lines)
    step_header_idx = None
    for idx, line in enumerate(lines):
        s = line.strip()
        if not s:
            continue
        if _STEP_HEADER_RE.match(s):
            split_idx = idx
            step_header_idx = idx
            break
        if _NUMBERED_RE.match(line):
            split_idx = idx
            break

    ing_lines = [ln for ln in lines[:split_idx] if ln.strip()]
    step_lines = [ln for ln in lines[split_idx:] if ln.strip()]
    if step_header_idx is not None:
        # убрать строку-заголовок блока шагов
        step_lines = [ln for ln in step_lines if not _STEP_HEADER_RE.match(ln.strip())]
    # если была строка вида «Приготовление: 1. ... 2. ...», снять префикс
    if step_lines:
        first = step_lines[0].strip()
        m = _HEADER_START_RE.match(first)
        if m and first.lower().startswith(_STEP_HEADERS):
            rest = first[m.end():].strip()
            step_lines[0] = rest
            step_lines = [ln for ln in step_lines if ln.strip()]

    ingredients_text = "\n".join(ing_lines).strip()
    preparation_text = "\n".join(step_lines).strip()

    # Ингредиенты
    ingredients: list[IngredientRow] = []
    for ln in ing_lines:
        s = _clean_line(ln)
        if not s:
            continue
        if _is_ing_header(s):
            continue
        ing = _parse_ingredient_line(s)
        if ing is not None:
            ingredients.append(ing)

    # Шаги
    steps: list[StepRow] = []
    numbered = [m for ln in step_lines for m in [_NUMBERED_RE.match(ln)] if m]
    if numbered:
        for ln in step_lines:
            m = _NUMBERED_RE.match(ln)
            if m:
                num = int(m.group(1))
                desc = m.group(2).strip()
                if desc:
                    steps.append(StepRow(step_number=num, instruction=desc))
    else:
        for ln in step_lines:
            step = ln.strip()
            if step:
                steps.append(StepRow(step_number=len(steps) + 1, instruction=step))
        if not steps and preparation_text:
            for i, sent in enumerate(re.split(r"(?<=[.!?])\s+", preparation_text), start=1):
                sent = sent.strip()
                if sent:
                    steps.append(StepRow(step_number=i, instruction=sent))

    steps.sort(key=lambda s: s.step_number)
    return {
        "ingredients": ingredients,
        "steps": steps,
        "ingredientsText": ingredients_text,
        "preparationText": preparation_text,
    }


def _parse_ingredient_line(line: str) -> IngredientRow | None:
    """Строка ингредиента: «Молоко — 50 мл», «Мука - 200 г», «Картофель 5 шт»."""
    name, rest = line, ""
    for sep in (" — ", " – ", " - ", "\t"):
        if sep in line:
            name, rest = line.split(sep, 1)
            break
    else:
        m = re.match(r"^(.*?)\s+(\d.*)$", line)
        if m:
            name, rest = m.group(1), m.group(2)
    name = name.strip().strip(":—–-").strip()
    rest = rest.strip()
    if not name:
        return None
    return _split_quantity(name, rest)
