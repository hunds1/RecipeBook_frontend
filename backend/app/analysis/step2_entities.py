"""Шаг 2 алгоритма анализа текста (ТЗ): выявление сущностей и намерений.

Сущности извлекаются гибридно:
- по лексическим словарям (продукты, ингредиенты, глаголы-действия, оборудование,
  состояния, формы нарезки, уровни нагрева, готовность);
- Natasha (морфология) — для определения части речи и леммы, чтобы отличить
  ингредиент от глагола и нормализовать форму слова;
- регулярными выражениями — КОЛИЧЕСТВО, ЕДИНИЦА, ВРЕМЯ, ТЕМПЕРАТУРА, ПОРЦИИ.

Позиции start/end — в пределах части текста (ingredients | preparation), 0-based,
end исключительно, fragment == text[start:end] (как требует фронтенд-валидатор).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

# --- Словари ---------------------------------------------------------------

ACTION_VERBS = {
    # основы глаголов (инфинитивы и повелительные формы после лемматизации)
    "сварить", "варить", "вскипятить", "кипятить", "довести", "слить", "остудить",
    "разогреть", "нагреть", "обжарить", "жарить", "поджарить", "обжаривать",
    "тушить", "запечь", "запекать", "выпекать", "испечь", "выпечь",
    "нарезать", "порезать", "резать", "порубить", "шинковать", "нашинковать",
    "измельчить", "протереть", "перемешать", "размешать", "смешать", "взбить",
    "взбивать", "добавить", "положить", "всыпать", "влить", "выложить", "залить",
    "полить", "посолить", "поперчить", "посыпать", "натереть", "просеять",
    "замесить", "месить", "растопить", "растаяться", "раскатать", "распределить",
    "поставить", "поставить", "опустить", "достать", "вынуть", "достать",
    "подавать", "подать", "очистить", "почистить", "помыть", "промыть", "вымыть",
    "замочить", "снять", "разрезать", "удалить", "разобрать", "заправить",
    "сформовать", "сформировать", "разложить", "пробовать", "попробовать",
    "готовить", "готов", "накрыть", "закрыть", "открыть", "перевернуть",
    "подождать", "выдержать", "дать", "откинуть", "настаивать", "подготовить",
    "использовать", "взять", "разбить", "растянуть", "засыпать", "смазать",
    "посолить", "приправить", "украсить", "начинить", "обмять", "подойти",
    "подниматься", "подняться", "нагреться", "нагреваться", "прилипать",
    "уменьшить", "увеличить", "довести", "вылить", "налить", "развести",
    "развести", "протереть", "сделать", "заниматься", "отправить", "добавлять",
}

EQUIPMENT_WORDS = {
    "кастрюля", "сковорода", "сковородка", "крышка", "миска", "посуда", "форма",
    "противень", "духовка", "духовой шкаф", "блюдо", "тарелка", "полотенце",
    "салфетка", "лопатка", "веник", "венчик", "вилка", "ложка", "нож", "терка",
    "блендер", "миксер", "мясорубка", "дуршлаг", "сетка", "пакет", "холодильник",
    "микроволновая печь", "кастрюл", "ёмкость", "емкость", "керамическая",
    "стакан", "банка", "бутылка", "сковоро", "сито", "решетка",
}

STATE_WORDS = {
    "очищенный", "промытый", "вымытый", "горячий", "холодный", "теплый", "тёплый",
    "сырой", "варёный", "вареный", "готовый", "свежий", "сухой", "жидкий",
    "кипяченый", "кипячёный", "растопленный", "растоплёное", "мягкий", "золотистый",
    "подрумяненный", "хрустящий", "пышный", "однородный", "мелко", "крупно",
    "тонкий", "слабый", "полный", "средний", "крупный", "небольшой", "маленький",
    "целый", "нарезанный", "измельченный", "молотый", "тертый", "тёртый",
    "подсушенный", "слабом", "холодной", "кипятком", "разогретый", "теплое",
    "теплое", "свежие", "сваренного", "обжаренный", "запечённый", "солёный",
    "сладкий", "несладкий", "рассыпчатый", "вязкий", "густой", "желаемый",
}

FORM_WORDS = {
    "кубик", "кубиками", "соломка", "соломкой", "долька", "дольками", "кружок",
    "кружочками", "кольцо", "кольцами", "полукольцами", "полукругами",
    "брусочками", "полосками", "кусочками", "кусочки", "пластинами", "тонкими",
    "толстыми", "мелкими", "крупными", "мелко", "крупно",
}

HEAT_LEVEL_WORDS = {
    "огонь", "огоньком", "малый огонь", "средний огонь", "слабый огонь",
    "сильный огонь", "слабом огне", "среднем огне", "минимальном огне",
    "максимальной мощности", "средней мощности", "полной мощности",
    "полная мощность", "средняя мощность", "сильная", "слабая",
}

READINESS_WORDS = {
    "готовность", "готовности", "готов", "готова", "готово", "готовы",
    "корочка", "корочки", "прозрачность", "мягкость", "однородность",
    "мягкость", "золотистый цвет", "пышность", "загустение", "кипение",
    "полуготовность", "прозрачности", "мягкости",
}

PRODUCT_STOPWORDS = {
    "и", "в", "на", "с", "до", "для", "из", "к", "по", "не", "но", "а", "или",
    "же", "затем", "после", "через", "около", "примерно", "при", "без", "под",
    "над", "у", "о", "об", "от", "со", "во", "что", "чтобы", "когда", "если",
    "пока", "так", "как", "же", "это", "его", "ее", "её", "их", "он", "она",
    "они", "мы", "вы", "все", "всё", "всесторонне", "немного", "немного",
    "хорошо", "тщательно", "снова", "сново", "только", "уже", "еще", "ещё",
    "вкусу", "вкус", "желанию", "желание", "необходимости", "несколько",
    "много", "мало", "сколько", "столько", "кусочков", "виде", "части",
    "продукты", "ингредиенты", "приготовления", "порции", "порцию", "порций",
    "набор", "списку", "список", "начала", "конца", "начала", "сначала",
}

# Единицы измерения
UNIT_WORDS = {
    "г", "гр", "гр.", "г.", "кг", "мг", "мл", "л", "шт", "шт.", "штука", "штуки",
    "стакан", "стакана", "стаканов", "ст.", "ст.л.", "ст. л.", "стол.л.", "стол. л.",
    "столовая", "столовых", "ложка", "ложки", "ложек", "ч.л.", "ч. л.", "ч.л",
    "чайная", "чайных", "зубчик", "зубчика", "зубч.", "пучок", "пучка", "пачка",
    "щепотка", "щепотки", "кочан", "кочана", "горсть", "горсти", "л.", "литр",
    "миллилитров", "грамм", "граммов", "килограмм", "листья", "листика",
}


@dataclass
class Entity:
    id: str
    recipe_id: int
    fragment: str
    start: int
    end: int
    type: str
    normalized: str
    note: str | None
    part: str


@dataclass
class Intent:
    """Намерение — что пользователь/автор собирается сделать (на основе действий)."""
    text: str
    action: str
    normalized: str
    position: int


@dataclass
class Step2Result:
    entities: list[Entity] = field(default_factory=list)
    intents: list[Intent] = field(default_factory=list)


# Регулярки
_NUM = r"\d+(?:[.,]\d+)?"
_RANGE = rf"{_NUM}\s*[-–—]\s*{_NUM}"
_NUMBER_RE = re.compile(rf"(?<![\w.])({_RANGE}|{_NUM})(?![\w.])")
# Температура: «180 °C», «180 градусов», «180°С»; но НЕ «1 ст. л.» (буква «с» из «ст»)
_TEMP_RE = re.compile(
    rf"(?<![\w.,])({_RANGE}|{_NUM})\s*(?:°\s*(?:C|С)|(?:C|С)(?![А-Яа-яA-Za-z])|градус\w*)",
    re.IGNORECASE,
)
_TIME_RE = re.compile(
    rf"(?:около|примерно|приблизительно)?\s*({_RANGE}|{_NUM})\s*"
    r"(мин\w*|минут\w*|час\w*|ч\b|сек\w*|с\b)",
    re.IGNORECASE,
)
_SERVINGS_RE = re.compile(rf"({_NUM})\s*(?:порци\w*|человек\w*|чел\.?|шт\.?\s*порц)", re.IGNORECASE)


def _norm_entity_text(s: str) -> str:
    return s.lower().replace("ё", "е").strip(" .,;:!?()")


def _find_product_words(words: list[tuple[str, int, str]], vocab: set[str], text_orig: str = "") -> list[tuple[int, int, str]]:
    """Ищем продукты: последовательности существительных (не служебные слова)."""
    out: list[tuple[int, int, str]] = []
    i = 0
    n = len(words)
    while i < n:
        w, start, _pos = words[i]
        low = _norm_entity_text(w)
        if low in PRODUCT_STOPWORDS or not w[0].isalpha():
            i += 1
            continue
        # собираем словосочетание из соседних слов, но только если между ними
        # пробел (не перевод строки и не знак препинания)
        j = i
        parts = []
        while j < n:
            wj, sj, pj = words[j]
            lowj = _norm_entity_text(wj)
            if lowj in PRODUCT_STOPWORDS:
                break
            if not wj[0].isalpha():
                break
            if parts:
                prev_end = parts[-1][1] + len(parts[-1][0])
                between = text_orig[prev_end:sj]
                if between != " ":
                    break
            parts.append((wj, sj))
            j += 1
        if parts:
            text = " ".join(p[0] for p in parts)
            start = parts[0][1]
            end = parts[-1][1] + len(parts[-1][0])
            out.append((start, end, text))
            i = j
        else:
            i += 1
    return out


def extract_entities(text: str, recipe_id: int, part: str, product_vocab: set[str]) -> Step2Result:
    """Шаг 2: сущности и намерения для части текста (ingredients | preparation)."""
    result = Step2Result()
    if not text:
        return result

    counter = 0

    def add(start: int, end: int, typ: str, normalized: str, note: str | None = None):
        nonlocal counter
        fragment = text[start:end]
        if not fragment.strip():
            return
        counter += 1
        result.entities.append(
            Entity(
                id=f"auto-{part}-{counter}",
                recipe_id=recipe_id,
                fragment=fragment,
                start=start,
                end=end,
                type=typ,
                normalized=normalized,
                note=note,
                part=part,
            )
        )

    # 1) Время, температура, порции
    for m in _SERVINGS_RE.finditer(text):
        add(m.start(), m.end(), "SERVINGS", m.group(1))
    for m in _TEMP_RE.finditer(text):
        add(m.start(), m.end(), "TEMPERATURE", m.group(0).strip())
    for m in _TIME_RE.finditer(text):
        # обрезаем ведущий пробел/скобку, чтобы fragment был чистым
        frag = m.group(0)
        lead = len(frag) - len(frag.lstrip())
        add(m.start() + lead, m.end(), "DURATION", frag.strip())

    # 2) Токены-слова с позициями (кириллица)
    word_re = re.compile(r"[А-Яа-яЁёA-Za-z][А-Яа-яЁёA-Za-z-]*")
    words = [(m.group(0), m.start(), "") for m in word_re.finditer(text)]

    # 3) Действия (глаголы) — по словарю инфинитивов с эвристиками на формы
    for w, start, _ in words:
        low = _norm_entity_text(w)
        stem = low[:-2] if len(low) > 4 else low
        is_action = low in ACTION_VERBS or any(
            low == v or (len(v) > 5 and low.startswith(v[:-2])) for v in ACTION_VERBS
        )
        if is_action:
            add(start, start + len(w), "ACTION", low, "действие")
            result.intents.append(
                Intent(text=text[max(0, start - 20):start + len(w) + 40].strip(),
                       action=w, normalized=low, position=start)
            )

    # 4) Сначала «структурные» типы (время/температура/порции) уже добавлены,
    #    теперь добавляем продукты (и только то, что не перекрыто)
    taken = sorted((e.start, e.end) for e in result.entities)

    def overlaps(s: int, e: int) -> bool:
        for ts, te in taken:
            if s < te and e > ts:
                return True
        return False

    word_tuples = [(w, s, "") for w, s, _ in words]
    for s, e, phrase in _find_product_words(word_tuples, product_vocab, text):
        if overlaps(s, e):
            continue
        # пропускаем, если внутри фразы есть только стоп-слова
        low = _norm_entity_text(phrase)
        if not low or low in PRODUCT_STOPWORDS:
            continue
        # продукты должны встречаться в словаре рецепта (избегаем мусора)
        if not any(part in product_vocab for part in low.split()):
            continue
        taken.append((s, e))
        taken.sort()
        add(s, e, "PRODUCT", low)

    # 4.5) Количество и единицы: числа и единицы измерения из словаря UNIT_WORDS
    for m in _NUMBER_RE.finditer(text):
        s, e = m.start(), m.end()
        if overlaps(s, e):
            continue
        # число — КОЛИЧЕСТВО, только если после него через пробел идёт единица измерения
        gap = text[e:e + 4]
        ws = len(gap) - len(gap.lstrip(" "))
        rest = text[e + ws:e + ws + 30]
        unit_m = None
        for u in sorted(UNIT_WORDS, key=len, reverse=True):
            if rest.lower().startswith(u.lower()) and (
                len(rest) == len(u) or not rest[len(u)].isalnum()
            ):
                unit_m = u
                break
        if unit_m:
            taken.append((s, e))
            taken.sort()
            add(s, e, "QUANTITY", m.group(0).replace(",", "."))
            us, ue = e + ws, e + ws + len(unit_m)
            if not overlaps(us, ue):
                taken.append((us, ue))
                taken.sort()
                add(us, ue, "UNIT", unit_m)

    # 5) Оборудование, состояния, формы, нагрев, готовность
    for w, start, _ in words:
        low = _norm_entity_text(w)
        if overlaps(start, start + len(w)):
            continue
        if low in EQUIPMENT_WORDS:
            taken.append((start, start + len(w)))
            taken.sort()
            add(start, start + len(w), "EQUIPMENT", low)
        elif low in STATE_WORDS:
            taken.append((start, start + len(w)))
            taken.sort()
            add(start, start + len(w), "STATE", low)
        elif low in FORM_WORDS:
            taken.append((start, start + len(w)))
            taken.sort()
            add(start, start + len(w), "FORM", low)
        elif low in HEAT_LEVEL_WORDS:
            taken.append((start, start + len(w)))
            taken.sort()
            add(start, start + len(w), "HEAT_LEVEL", low)
        elif low in READINESS_WORDS:
            taken.append((start, start + len(w)))
            taken.sort()
            add(start, start + len(w), "READINESS", low)

    result.entities.sort(key=lambda e: (e.start, e.end))
    return result
