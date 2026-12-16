"""Exercise 3: where the three missing clauses sit in their pools.
Book: Chapter 9, section 9.6
Run: python3 solutions/ch09/ex3_failure_drilldown.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2] / "ch09"))
from gold_data import load, rank

questions, chunks, vectors = load()
by_id = {q["id"]: q for q in questions}
for question_id, missing in (("G047", "1.2"), ("G049", "4.3"),
                             ("G068", "9.2")):
    question = by_id[question_id]
    version = question["expected_versions"][0]
    hits = rank(vectors[question_id], chunks, question["product"],
                version, k=30)
    for place, (score, metadata) in enumerate(hits, start=1):
        if metadata.get("clause_id") == missing:
            print(f"{question_id} clause {missing}: pool rank {place} "
                  f"of {len(hits)}, score {score:.3f}")
