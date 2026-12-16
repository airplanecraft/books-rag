"""Exercise 3: rerank the hybrid top-5 against the top-10.
Book: Chapter 11, section 11.5
Run: python3 solutions/ch11/ex3_candidate_width.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2] / "ch11"))
from hybrid_search import candidates
from measures import score
from rerank import machine_check, reorder

questions, runs, _ = candidates()
cache = json.loads((Path(__file__).parents[2] / "ch11"
                    / "rerank-scores.json").read_text(
                        encoding="utf-8"))
for width in (5, 10):
    reranked = [reorder(hits[:width],
                        cache["questions"][q["id"]]["scores"]
                        [:width])
                for q, hits in zip(questions, runs["hybrid"])]
    result = score(questions, reranked)
    print(f"width {width}: recall@5 {result['recall5']}/50, "
          f"MRR {result['mrr']:.3f}, supporting "
          f"{result['supporting']} entries, version violations "
          f"{machine_check(questions, reranked)}")
