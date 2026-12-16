"""Exercise 1: strict recall at k = 1, 3, 5, 10, both runs.
Book: Chapter 9, section 9.5
Run: python3 solutions/ch09/ex1_recall_at_3.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2] / "ch09"))
from gold_data import MAIN, expected, load, rank, triple

questions, chunks, vectors = load()
main = [q for q in questions if q["category"] in MAIN]
for k in (1, 3, 5, 10):
    counts = []
    for filtered in (False, True):
        found = 0
        for question in main:
            hits = rank(vectors[question["id"]], chunks,
                        question["product"] if filtered else None,
                        question["expected_versions"][0] if filtered
                        else None, k=k)
            found += expected(question) <= {triple(m) for _, m in hits}
        counts.append(found)
    print(f"recall@{k}: no filter {counts[0]}/50, "
          f"version filter {counts[1]}/50")
