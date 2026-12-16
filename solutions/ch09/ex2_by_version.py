"""Exercise 2: filtered strict recall@5 split by expected version.
Book: Chapter 9, section 9.5
Run: python3 solutions/ch09/ex2_by_version.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2] / "ch09"))
from gold_data import MAIN, expected, load, rank, triple

questions, chunks, vectors = load()
main = [q for q in questions if q["category"] in MAIN]
for version in ("2022", "2023", "2024", "2025", "2026"):
    subset = [q for q in main if q["expected_versions"] == [version]]
    found = 0
    for question in subset:
        hits = rank(vectors[question["id"]], chunks,
                    question["product"], version, k=5)
        found += expected(question) <= {triple(m) for _, m in hits}
    print(f"version {version}: recall@5 {found}/{len(subset)}")
