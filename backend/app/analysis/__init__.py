"""Фасад анализа текста по ТЗ (4 шага)."""
from __future__ import annotations

from .pipeline import (  # noqa: F401
    AnalysisResult,
    analyze_text,
    build_product_vocab,
    entities_from_text,
    parse_ingredient_lines,
    split_parts,
)
