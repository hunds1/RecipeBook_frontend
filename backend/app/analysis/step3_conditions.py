"""Шаг 3 алгоритма анализа текста (ТЗ): выявление причинно-следственных связей
для формулирования частей «Если (…) и То (…)» (правила для базы знаний).

Подход rule-based:
- предложения-условия вводятся словами «если», «когда», «как только», «пока»,
  «до тех пор, пока», «при желании» и т.п.;
- условие — часть до запятой/маркера; следствие — после;
- если маркер внутри предложения («…, если нужно, добавляем соль») — следствие
  основная часть, условие — вводная;
- результат: список правил {if, then, sentence, condition_type}.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

# Маркеры условия (в порядке приоритета)
_COND_MARKERS = [
    (r"до\s+тех\s+пор\s*,?\s*пока", "до тех пор, пока"),
    (r"как\s+только", "как только"),
    (r"каждый\s+раз\s*,?\s*когда", "когда"),
    (r"когда", "когда"),
    (r"если", "если"),
    (r"пока", "пока"),
    (r"при\s+желании", "при желании"),
    (r"при\s+необходимости", "при необходимости"),
]


@dataclass
class ConditionRule:
    if_clause: str
    then_clause: str
    sentence: str
    marker: str
    confidence: float = 0.6


@dataclass
class Step3Result:
    rules: list[ConditionRule] = field(default_factory=list)


def _split_sentences(text: str) -> list[str]:
    out: list[str] = []
    for line in (text or "").split("\n"):
        line = line.strip()
        if not line:
            continue
        for s in re.split(r"(?<=[.!?])\s+", line):
            s = s.strip()
            if s:
                out.append(s)
    return out


def _match_marker(sentence_lower: str) -> tuple[str, int] | None:
    """Возвращает (маркер, позиция) первого вхождения условия."""
    best: tuple[str, int] | None = None
    for pattern, name in _COND_MARKERS:
        m = re.search(pattern, sentence_lower)
        if m and (best is None or m.start() < best[1]):
            best = (name, m.start())
    return best


def extract_conditions(text: str) -> Step3Result:
    """Шаг 3: находит предложения-условия и формулирует правила Если → То."""
    result = Step3Result()
    for sentence in _split_sentences(text):
        low = sentence.lower().replace("ё", "е")
        if not re.search(r"\b(если|когда|пока|как\s+только|до\s+тех\s+пор|при\s+желании|при\s+необходимости)\b", low):
            continue
        hit = _match_marker(low)
        if hit is None:
            continue
        marker, pos = hit

        rule = _build_rule(sentence, low, marker, pos)
        if rule is not None:
            result.rules.append(rule)
    return result


def _build_rule(sentence: str, low: str, marker: str, pos: int) -> ConditionRule | None:
    """Разбивает предложение на условие и следствие по маркеру и запятым."""
    # Находим конец маркера в оригинале (по длине маркера)
    marker_len = {
        "до тех пор, пока": len("до тех пор, пока"),
        "как только": len("как только"),
        "когда": len("когда"),
        "если": len("если"),
        "пока": len("пока"),
        "при желании": len("при желании"),
        "при необходимости": len("при необходимости"),
    }[marker]
    after = pos + marker_len

    # Вариант A: «Когда X, Y» — условие до первой запятой после маркера
    tail = sentence[after:]
    comma = tail.find(",")
    semicolon = tail.find(";")
    cut = min([c for c in (comma, semicolon) if c != -1], default=-1)

    if cut != -1:
        if_clause = sentence[pos:after + cut].strip(" ,;:—-")
        then_clause = sentence[after + cut + 1:].strip(" ,;:—-.")
        if if_clause and then_clause and len(then_clause) > 2:
            return ConditionRule(if_clause=if_clause, then_clause=then_clause,
                                 sentence=sentence, marker=marker)

    # Вариант B: «Если …, то …» — ищем «то» после условия
    to_m = re.search(r"\bто\b", low[after:])
    if to_m:
        to_pos = after + to_m.start()
        if_clause = sentence[after:to_pos].strip(" ,;:—-")
        then_clause = sentence[to_pos + 2:].strip(" ,;:—-.")
        if if_clause and then_clause:
            return ConditionRule(if_clause=if_clause, then_clause=then_clause,
                                 sentence=sentence, marker=marker)

    # Вариант C: вводное условие «…, если нужно, …» — условие короткое, следствие — всё остальное
    if marker in ("если", "при желании", "при необходимости"):
        # остаток до следующей запятой = условие
        rest = sentence[after:]
        cut2 = rest.find(",")
        if cut2 != -1 and cut2 < 40:
            if_clause = (marker + " " + sentence[after:after + cut2]).strip(" ,;:—-")
            then_clause = (sentence[:pos] + " " + sentence[after + cut2 + 1:]).strip(" ,;:—-.")
            if if_clause and then_clause:
                return ConditionRule(if_clause=if_clause, then_clause=then_clause,
                                     sentence=sentence, marker=marker)

    # Вариант D: «до тех пор, пока …» — условие = «пока …», следствие = часть до маркера
    if marker == "до тех пор, пока":
        if_clause = sentence[pos + len("до тех пор,"):].strip(" ,;:—-.")
        then_clause = sentence[:pos].strip(" ,;:—-.")
        if if_clause and then_clause:
            return ConditionRule(if_clause=if_clause, then_clause=then_clause,
                                 sentence=sentence, marker=marker)

    # Вариант E: «Пока X, делаем Y» без запятой — условие до конца предложения.
    # Если следствия нет — правило неполное, не берём его в базу знаний.
    return None
