"""Exercise 1: give the dense list a heavier fusion vote.
Book: Chapter 11, section 11.4
Run: python3 solutions/ch11/ex1_dense_weight.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2] / "ch11"))
from data import tie_break
from hybrid_search import rankings
from measures import score


def weighted_fuse(dense: list[dict], keyword: list[dict],
                  weight: float) -> list[dict]:
    votes: dict[int, float] = {}
    chunks: dict[int, dict] = {}
    for ranking, vote in ((dense, weight), (keyword, 1.0)):
        for rank, chunk in enumerate(ranking, start=1):
            votes[id(chunk)] = (votes.get(id(chunk), 0.0)
                                + vote / (60 + rank))
            chunks[id(chunk)] = chunk
    return sorted(chunks.values(), key=lambda chunk: (
        -votes[id(chunk)], tie_break(chunk["metadata"])))


questions, runs = rankings()
for weight in (1.0, 2.0, 3.0):
    fused = [weighted_fuse(d, k, weight) for d, k in
             zip(runs["dense"], runs["keyword"])]
    result = score(questions, fused)
    print(f"dense weight {weight:.0f}: recall@5 "
          f"{result['recall5']}/50, MRR {result['mrr']:.3f}, "
          f"supporting {result['supporting']} entries")
