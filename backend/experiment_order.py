"""Сравнение очередности шагов анализа на корпусе (ТЗ: «очередностью надо поэкспериментировать»)."""
from __future__ import annotations

import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BACKEND_DIR))

from app.analysis.order_experiment import ORDERS, run_order  # noqa: E402
from app.seed import load_excel  # noqa: E402


def _overlap(a, b) -> bool:
    return a[0] < b[1] and b[0] < a[1]


def evaluate_order(order: str) -> dict:
    rows = load_excel()
    tp = fp = fn = 0
    rules = conflicts = noise_entities = 0
    for row in rows:
        ings = [
            {"name": i.name, "quantity": i.quantity, "unit": i.unit, "quantityText": i.quantity_text}
            for i in row.ingredients
        ]
        raw = (row.ingredients_text or "") + "\n\nПриготовление:\n" + (row.preparation_text or "")
        r = run_order(raw, order, ingredients=ings, base_servings=row.base_servings)
        rules += len(r.rules)
        conflicts += len(r.contradictions)
        noise_entities += r.metrics.get("entities_in_noise", 0)
        gold = {
            "ingredients": [e for e in row.entities if e.part == "ingredients"],
            "preparation": [e for e in row.entities if e.part == "preparation"],
        }
        pred = {
            "ingredients": [e for e in r.entities if e["part"] == "ingredients"],
            "preparation": [e for e in r.entities if e["part"] == "preparation"],
        }
        for part in ("ingredients", "preparation"):
            used: set[int] = set()
            for g in gold[part]:
                hit = None
                for j, p in enumerate(pred[part]):
                    if j in used:
                        continue
                    if _overlap((g.start, g.end), (p["start"], p["end"])):
                        hit = j
                        break
                if hit is not None:
                    used.add(hit)
                    tp += 1
                else:
                    fn += 1
            fp += sum(1 for j in range(len(pred[part])) if j not in used)
    p = tp / (tp + fp) if tp + fp else 0
    rcl = tp / (tp + fn) if tp + fn else 0
    f1 = 2 * p * rcl / (p + rcl) if p + rcl else 0
    return {
        "order": order,
        "precision": round(p, 3),
        "recall": round(rcl, 3),
        "f1": round(f1, 3),
        "rules": rules,
        "conflicts": conflicts,
        "noiseEntities": noise_entities,
    }


if __name__ == "__main__":
    for order in ORDERS:
        print(evaluate_order(order))
