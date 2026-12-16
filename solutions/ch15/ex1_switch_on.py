"""Exercise 1: flip the hybrid switch, watch the pool stay put.
Book: Chapter 15, section 15.7
Run: python3 solutions/ch15/ex1_switch_on.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2] / "ch15"))
from acceptance_support import MAIN, load_gold, rank, retrieval_score
from desk_pack import side_pack
from desk_switches import DeskConfig

# Deterministic half: the dense acceptance column must not move.
questions, vectors = load_gold()
main = [q for q in questions if q["category"] in MAIN]
runs = [rank(vectors[q["id"]], q["product"],
             q["expected_versions"][0]) for q in main]
score = retrieval_score(main, runs)
print(f"dense recall@5: {score['recall5']}/50, MRR {score['mrr']:.3f}")
print("hybrid switch: DeskConfig(use_hybrid=True) reorders inside")
print("the pool only; acceptance must be re-run before it ships.")
print(f"default switches: hybrid={DeskConfig().use_hybrid}, "
      f"rerank={DeskConfig().use_rerank}")
