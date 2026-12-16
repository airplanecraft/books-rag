"""Exercise 1: nearest neighbours of one clause, from the cache.
Book: Chapter 5, section 5.3
Run: python3 solutions/ch05/ex1_clause_neighbours.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2] / "ch05"))
from nearest_neighbours import label, load_cache, rank

chunks = load_cache()["chunks"]
target = next(chunk for chunk in chunks
              if chunk["metadata"].get("clause_id") == "3.2"
              and chunk["metadata"]["product"] == "family-health"
              and chunk["metadata"]["version"] == "2024")
others = [chunk for chunk in chunks if chunk is not target]
print("Nearest neighbours of family-health/2024/3.2 (itself removed):")
for place, (score, chunk) in enumerate(rank(others, target["vector"])[:6],
                                       start=1):
    heading = chunk["metadata"].get("heading", "supporting document")
    print(f"  {place}  {label(chunk)} {score:.4f}  {heading}")
print("The other versions of the same clause crowd the top.")
