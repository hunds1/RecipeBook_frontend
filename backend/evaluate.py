"""Оценка качества шага 2 (сущности) на размеченном корпусе аналитика.

Сравнивает извлечённые сущности с ручной разметкой (лист «Сущности» Excel):
- матчинг по пересечению позиций (start/end) в пределах одной части текста;
- precision / recall / F1.

Запуск:  python backend/evaluate.py [--method nlp|rule]
"""
from __future__ import annotations

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BACKEND_DIR))

from app.analysis.pipeline import build_product_vocab  # noqa: E402
from app.analysis.step2_entities import extract_entities  # noqa: E402
from app.seed import load_excel  # noqa: E402


def _overlap(a: tuple[int, int], b: tuple[int, int]) -> bool:
    return a[0] < b[1] and b[0] < a[1]


def evaluate(method: str = "nlp") -> dict:
    rows = load_excel()

    if method == "nlp":
        from app.analysis.step2_nlp import extract_entities_nlp as extract

        def run(text, part, vocab):
            return extract(text, 0, part, vocab).entities
    else:
        def run(text, part, vocab):
            return extract_entities(text, 0, part, vocab).entities

    tp = fp = fn = 0
    per_type_tp: dict[str, int] = {}
    for row in rows:
        ings = [
            {"name": i.name, "quantity": i.quantity, "unit": i.unit, "quantityText": i.quantity_text}
            for i in row.ingredients
        ]
        vocab = build_product_vocab(ings)
        for part, text in (("ingredients", row.ingredients_text), ("preparation", row.preparation_text)):
            gold = [e for e in row.entities if e.part == part]
            pred = run(text or "", part, vocab)
            used: set[int] = set()
            for g in gold:
                hit = None
                for j, p in enumerate(pred):
                    if j in used:
                        continue
                    if _overlap((g.start, g.end), (p.start, p.end)):
                        hit = j
                        break
                if hit is not None:
                    used.add(hit)
                    tp += 1
                    per_type_tp[g.type] = per_type_tp.get(g.type, 0) + 1
                else:
                    fn += 1
            fp += sum(1 for j in range(len(pred)) if j not in used)

    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return {
        "method": method,
        "precision": round(precision, 3),
        "recall": round(recall, 3),
        "f1": round(f1, 3),
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "per_type_tp": per_type_tp,
    }


if __name__ == "__main__":
    method = "nlp"
    if "--method" in sys.argv:
        method = sys.argv[sys.argv.index("--method") + 1]
    r = evaluate(method)
    print(
        f"method={r['method']}  precision={r['precision']:.3f}  recall={r['recall']:.3f}  "
        f"F1={r['f1']:.3f}  (TP={r['tp']}, FP={r['fp']}, FN={r['fn']})"
    )
