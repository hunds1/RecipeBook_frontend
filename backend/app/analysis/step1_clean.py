"""Шаг 1 алгоритма анализа текста (ТЗ): отбрасывание несущественной информации.

Удаляем рекламу, служебные фразы, ссылки, e-mail, хэштеги и т.п.
Возвращаем очищенный текст и список отброшенных фрагментов с причиной.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

_NOISE_SENTENCE_RE = re.compile(
    r"^\s*(?:"
    r"приятного\s+аппетита|"
    r"совет\s*[:—-]|"
    r"лайфхак\s*[:—-]|"
    r"подписывайтесь|"
    r"ставьте\s+лайк|"
    r"читайте\s+также|"
    r"смотрите\s+также|"
    r"фото\s*[№#]?\s*\d+|"
    r"источник\s*[:—-]|"
    r"автор\s*[:—-]|"
    r"сайт\s*[:—-]"
    r")",
    re.IGNORECASE,
)

_URL_RE = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)
_EMAIL_RE = re.compile(r"\S+@\S+\.\S+")
_HASHTAG_RE = re.compile(r"(?<!\w)#\w+")
_MULTI_SPACE_RE = re.compile(r"[ \t]{2,}")


@dataclass
class DroppedFragment:
    text: str
    reason: str


def drop_insignificant(text: str) -> tuple[str, list[DroppedFragment]]:
    """Шаг 1: удаляет несущественные фрагменты. Возвращает (очищенный текст, удалённые)."""
    dropped: list[DroppedFragment] = []
    if not text:
        return "", dropped

    cleaned = text.replace("\r\n", "\n").replace("\r", "\n")

    for regex, reason in ((_URL_RE, "ссылка"), (_EMAIL_RE, "e-mail"), (_HASHTAG_RE, "хэштег")):
        for m in regex.findall(cleaned):
            dropped.append(DroppedFragment(text=m, reason=reason))
        cleaned = regex.sub(" ", cleaned)

    out_lines: list[str] = []
    for line in cleaned.split("\n"):
        line = line.strip()
        if not line:
            out_lines.append("")
            continue
        sentences = re.split(r"(?<=[.!?])\s+", line)
        kept: list[str] = []
        for s in sentences:
            if _NOISE_SENTENCE_RE.match(s):
                dropped.append(DroppedFragment(text=s.strip(), reason="реклама/служебная фраза"))
            elif s.strip():
                kept.append(s.strip())
        if kept:
            out_lines.append(" ".join(kept))

    cleaned = "\n".join(out_lines)
    cleaned = _MULTI_SPACE_RE.sub(" ", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip()

    # После удаления шумного фрагмента мог остаться «висячий» номер шага
    # («… при 180 °C. 3.») или пустой пункт — убираем.
    cleaned = re.sub(r"[ \t]+(\d+)[.)](?=\s*$)", "", cleaned, flags=re.MULTILINE)
    cleaned = re.sub(r"\n\s*\d+[.)]\s*(?=\n|$)", "", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip()
    return cleaned, dropped
