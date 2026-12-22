"""Шаг 2 (НС-вариант): выявление сущностей с помощью Natasha.

Natasha даёт сегментацию, морфологию (POS, леммы) и синтаксис.
На их основе размечаем сущности: КОЛИЧЕСТВО/ЕДИНИЦА/ВРЕМЯ/ТЕМПЕРАТУРА/ПОРЦИИ
регулярками; ДЕЙСТВИЯ — глаголы (VERB/INFN/ADV-повелительные) по словарю лемм;
ПРОДУКТЫ — NOUN по словарю (ингредиенты рецепта + базовый); ОБОРУДОВАНИЕ,
СОСТОЯНИЕ, ФОРМА, ГОТОВНОСТЬ — по словарям с учётом лемм.

Формат результата совпадает с rule-based шагом 2 (Entity/Intent/Step2Result).
"""
from __future__ import annotations

import re
from dataclasses import dataclass

from .step2_entities import (
    ACTION_VERBS,
    EQUIPMENT_WORDS,
    STATE_WORDS,
    FORM_WORDS,
    READINESS_WORDS,
    PRODUCT_STOPWORDS,
    UNIT_WORDS,
    _TEMP_RE,
    _TIME_RE,
    _SERVINGS_RE,
    _NUMBER_RE,
    Entity,
    Intent,
    Step2Result,
)
from .pipeline import build_product_vocab

# Слова, которые часто попадаются как «оборудование/состояние», но являются
# шумом (FP) — исключаем из словарей при НС-разметке.
_EQUIPMENT_STOP = {"блюдо", "ложка", "ложки", "ложкой", "посуда", "посуде", "посуду", "пакет", "сетка", "вставной", "ёмкость", "емкость"}
_STATE_STOP = {"мелко", "крупно", "небольшой", "небольшие", "небольшими", "маленький", "маленьких", "тонкими", "целым", "целая"}
_FORM_STOP = {"кусочками", "кусочки", "кусочки", "кусочков", "кольцами", "полосками"}
_READINESS_STOP = {"готовности", "готовность", "готов", "готова", "готово", "готовы", "кипении", "кипение", "кипения", "мягкости", "прозрачности", "корочка", "корочки"}
_ACTION_STOP = {"использовать", "дать", "подходить", "подойти", "подготовить"}
_ACTION_EXTRA_LEMMAS = {"нарежьте", "нарезать", "помойте", "помыть", "почистите", "почистить", "нагрейте", "нагреть", "обжарьте", "обжарить", "взбить", "варить", "сварить", "слить", "полить", "посолить", "поставить", "нарезаем", "добавляем", "снимаем", "промыть", "положить", "добавить", "выложить"}

_PHRASE_PATTERNS: list[tuple[str, str]] = [
    (r"по\s+вкусу", "QUANTITY_TEXT"),
    (r"по\s+желанию", "CONDITION"),
    (r"при\s+желании", "CONDITION"),
    (r"если\s+нужно", "CONDITION"),
    (r"при\s+необходимости", "CONDITION"),
    (r"до\s+готовности", "READINESS"),
    (r"до\s+полуготовности", "READINESS"),
    (r"до\s+полной\s+готовности", "READINESS"),
    (r"до\s+золотист\w+", "READINESS"),
    (r"до\s+кипения", "READINESS"),
    (r"до\s+прозрачности(?:\s+и\s+мягкости)?", "READINESS"),
    (r"до\s+однородности", "READINESS"),
    (r"до\s+сгущения", "READINESS"),
    (r"до\s+появления\s+пузырьков", "READINESS"),
    (r"до\s+мягкости", "READINESS"),
    (r"на\s+пару", "METHOD"),
    (r"на\s+слабом\s+огне", "HEAT_LEVEL"),
    (r"на\s+среднем\s+огне", "HEAT_LEVEL"),
    (r"на\s+сильном\s+огне", "HEAT_LEVEL"),
    (r"на\s+минимальном\s+огне", "HEAT_LEVEL"),
    (r"полной\s+мощности", "HEAT_LEVEL"),
    (r"средней\s+мощности", "HEAT_LEVEL"),
    (r"слабом\s+кипении", "HEAT_LEVEL"),
    (r"до\s+среднего\s+уровня", "HEAT_LEVEL"),
    (r"за\s+закрытой\s+крышкой", "CONDITION"),
    (r"под\s+крышкой", "CONDITION"),
    (r"в\s+теплое\s+место", "CONDITION"),
    (r"теплое\s+место", "CONDITION"),
]
_PHRASE_RES = [(re.compile(p, re.IGNORECASE), t) for p, t in _PHRASE_PATTERNS]

# Фильтр продуктов: номенклатура, не попадающая в PRODUCT
_PRODUCT_STOP_POS = {"ADP", "CONJ", "CCONJ", "PRCL", "PART", "NUM", "PUNCT", "ADV"}


@dataclass
class _Token:
    text: str
    start: int
    end: int
    pos: str
    lemma: str
    rel: str = ""


_NLP = None


def get_nlp():
    global _NLP
    if _NLP is None:
        from natasha import (
            Segmenter,
            MorphVocab,
            Doc,
            NewsEmbedding,
            NewsMorphTagger,
            NewsSyntaxParser,
        )

        _NLP = (
            Segmenter(),
            MorphVocab(),
            NewsMorphTagger(NewsEmbedding()),
            NewsSyntaxParser(NewsEmbedding()),
            Doc,
        )
    return _NLP


def _tokenize(text: str) -> list[_Token]:
    seg, morph_vocab, morph, syntax, Doc = get_nlp()
    doc = Doc(text)
    doc.segment(seg)
    doc.tag_morph(morph)
    try:
        doc.parse_syntax(syntax)
    except Exception:
        pass
    out: list[_Token] = []
    for t in doc.tokens:
        try:
            t.lemmatize(morph_vocab)
        except Exception:
            pass
        out.append(
            _Token(
                text=t.text,
                start=t.start,
                end=t.stop,
                pos=t.pos or "",
                lemma=(t.lemma or t.text.lower()),
                rel=getattr(t, "rel", "") or "",
            )
        )
    return out


def _norm(s: str) -> str:
    return s.lower().replace("ё", "е")


def extract_entities_nlp(
    text: str, recipe_id: int, part: str, product_vocab: set[str] | None = None
) -> Step2Result:
    """Шаг 2 на основе Natasha: сущности + намерения."""
    result = Step2Result()
    if not text:
        return result

    vocab = product_vocab or build_product_vocab(None)
    tokens = _tokenize(text)

    counter = 0

    def add(start: int, end: int, typ: str, normalized: str, note: str | None = None):
        nonlocal counter
        fragment = text[start:end]
        if not fragment.strip():
            return
        counter += 1
        result.entities.append(
            Entity(
                id=f"nlp-{part}-{counter}",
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

    taken: list[tuple[int, int]] = []

    def overlaps(s: int, e: int) -> bool:
        return any(s < te and e > ts for ts, te in taken)

    def take(s: int, e: int):
        taken.append((s, e))

    # --- Фразовые конструкции: «по вкусу», «до готовности», «на пару» и т.п. ---
    for rx, typ in _PHRASE_RES:
        for m in rx.finditer(text):
            if overlaps(m.start(), m.end()):
                continue
            add(m.start(), m.end(), typ, m.group(0).strip()); take(m.start(), m.end())

    # --- Регулярные: порции, температура, время ---
    for m in _SERVINGS_RE.finditer(text):
        if not overlaps(m.start(), m.end()):
            add(m.start(), m.end(), "SERVINGS", m.group(1)); take(m.start(), m.end())
    for m in _TEMP_RE.finditer(text):
        if not overlaps(m.start(), m.end()):
            add(m.start(), m.end(), "TEMPERATURE", m.group(0).strip()); take(m.start(), m.end())
    for m in _TIME_RE.finditer(text):
        frag = m.group(0).strip()
        if not frag or overlaps(m.start(), m.end()):
            continue
        add(m.start(), m.end(), "DURATION", frag); take(m.start(), m.end())

    # --- Количество и единицы: число + следующая единица ---
    for m in _NUMBER_RE.finditer(text):
        s, e = m.start(), m.end()
        if overlaps(s, e):
            continue
        gap = text[e:e + 4]
        ws = len(gap) - len(gap.lstrip(" "))
        rest = text[e + ws:e + ws + 30]
        unit = None
        for u in sorted(UNIT_WORDS, key=len, reverse=True):
            if rest.lower().startswith(u.lower()) and (
                len(rest) == len(u) or not rest[len(u)].isalnum()
            ):
                unit = u
                break
        if unit:
            add(s, e, "QUANTITY", m.group(0).replace(",", ".")); take(s, e)
            us, ue = e + ws, e + ws + len(unit)
            if not overlaps(us, ue):
                add(us, ue, "UNIT", unit); take(us, ue)

    # --- Действия (глаголы) + намерения ---
    for t in tokens:
        if overlaps(t.start, t.end):
            continue
        low = _norm(t.text)
        lemma = _norm(t.lemma)
        is_verb = t.pos in ("VERB", "INFN")
        is_imperative = t.pos == "ADV" and low.endswith(("те", "йте", "ьте"))
        if not (is_verb or is_imperative):
            continue
        if low in _ACTION_STOP or lemma in _ACTION_STOP:
            continue
        if (
            lemma in ACTION_VERBS
            or low in _ACTION_EXTRA_LEMMAS
            or lemma in _ACTION_EXTRA_LEMMAS
            or any(len(v) > 5 and lemma.startswith(v[:-2]) for v in ACTION_VERBS)
            or any(len(v) > 5 and low.startswith(v[:-2]) for v in _ACTION_EXTRA_LEMMAS)
        ):
            add(t.start, t.end, "ACTION", lemma, "действие"); take(t.start, t.end)
            result.intents.append(
                Intent(
                    text=text[max(0, t.start - 20):t.end + 40].strip(),
                    action=t.text,
                    normalized=lemma,
                    position=t.start,
                )
            )

    # --- Оборудование / состояние / форма / нагрев / готовность ---
    for t in tokens:
        if overlaps(t.start, t.end):
            continue
        low = _norm(t.text)
        lemma = _norm(t.lemma)
        if (low in EQUIPMENT_WORDS or lemma in EQUIPMENT_WORDS) and low not in _EQUIPMENT_STOP and lemma not in _EQUIPMENT_STOP:
            add(t.start, t.end, "EQUIPMENT", lemma); take(t.start, t.end)
        elif (low in STATE_WORDS or lemma in STATE_WORDS) and low not in _STATE_STOP:
            add(t.start, t.end, "STATE", lemma); take(t.start, t.end)
        elif (low in FORM_WORDS or lemma in FORM_WORDS) and low not in _FORM_STOP:
            add(t.start, t.end, "FORM", lemma); take(t.start, t.end)
        elif (low in READINESS_WORDS or lemma in READINESS_WORDS) and low not in _READINESS_STOP:
            add(t.start, t.end, "READINESS", lemma); take(t.start, t.end)

    # --- Продукты: NOUN/ADJF по словарю (ингредиенты рецепта + базовый) ---
    i = 0
    n = len(tokens)
    while i < n:
        t = tokens[i]
        if t.pos != "NOUN":
            i += 1
            continue
        low = _norm(t.text)
        lemma = _norm(t.lemma)
        if overlaps(t.start, t.end) or low in PRODUCT_STOPWORDS or lemma in PRODUCT_STOPWORDS:
            i += 1
            continue
        in_vocab = low in vocab or lemma in vocab
        if not in_vocab:
            i += 1
            continue
        s, e = t.start, t.end
        # расширяем вправо: «NOUN ADJF» или «ADJF NOUN» через один пробел
        j = i + 1
        while j < n and tokens[j].pos in ("ADJF", "NOUN") and tokens[j].start == e + 1:
            if _norm(tokens[j].text) in PRODUCT_STOPWORDS:
                break
            e = tokens[j].end
            j += 1
        k = i - 1
        while k >= 0 and tokens[k].pos == "ADJF" and tokens[k].end == s - 1:
            if _norm(tokens[k].text) in PRODUCT_STOPWORDS:
                break
            s = tokens[k].start
            k -= 1
        if overlaps(s, e):
            i = j
            continue
        add(s, e, "PRODUCT", _norm(text[s:e])); take(s, e)
        i = j

    result.entities.sort(key=lambda e: (e.start, e.end))
    return result
