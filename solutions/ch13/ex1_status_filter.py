"""Exercise 1: add a status test to the pool; watch the past vanish.
Book: Chapter 13, section 13.2
Run: python3 solutions/ch13/ex1_status_filter.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).parents[2]
sys.path.insert(0, str(ROOT / "ch13"))
from corpus import load_corpus, load_vectors
from drills import build_pair
from pack import in_pool, question_vectors, rank

corpus, vectors = load_corpus(), load_vectors()
_, points = build_pair(ROOT / "workspace" / "qdrant-ch13-ex1",
                       corpus, vectors)
questions = question_vectors()
pool = [p for p in points
        if in_pool(p["metadata"], "family-health", "2024")]
current = [p for p in pool if p["metadata"]["status"] == "current"]
hits = rank(questions["G007"], points, "family-health", "2024", k=5)
print(f"2024 pool without a status test: {len(pool)} points")
print(f"2024 pool with status=current added: {len(current)} points")
print("Top hit without the status test: "
      f"{hits[0][1]['metadata']['clause_id']} "
      f"({hits[0][1]['metadata']['status']})")
print("Every 2024 clause is superseded, so the status test leaves "
      "only the FAQ page: the stale USD 200,000 would answer alone.")
