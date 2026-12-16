"""Exercise 3: filter to one version before ranking a Chinese question.
Book: Chapter 5, section 5.4
Run: python3 solutions/ch05/ex3_filter_before_rank.py
"""
import json, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2] / "ch05"))
from nearest_neighbours import QUERY_CACHE, label, load_cache, rank

chunks = load_cache()["chunks"]
queries = json.loads(QUERY_CACHE.read_text(encoding="utf-8"))["queries"]
question = next(q for q in queries if q["name"] == "zh_waiting")
print(f"Q (Chinese): {question['text']}")
print("Unfiltered, every product and version allowed:")
for place, (score, chunk) in enumerate(rank(chunks, question["vector"])[:5],
                                       start=1):
    print(f"  {place}  {label(chunk)} {score:.4f}")
allowed = [chunk for chunk in chunks
           if chunk["metadata"]["product"] == "family-health"
           and chunk["metadata"].get("version") == "2024"]
print(f"Filtered first to family-health 2024 ({len(allowed)} chunks):")
for place, (score, chunk) in enumerate(rank(allowed, question["vector"])[:5],
                                       start=1):
    print(f"  {place}  {label(chunk)} {score:.4f}")
print("The filter removed the wrong versions before ranking began.")
