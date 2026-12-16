"""Exercise 2: storage arithmetic at this dimension, and double it.
Book: Chapter 5, section 5.5
Run: python3 solutions/ch05/ex2_storage_arithmetic.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2] / "ch05"))
from embed_clauses import CACHE
from nearest_neighbours import load_cache

cache = load_cache()
dimension = cache["dimension"]
print(f"Dimension: {dimension} numbers per chunk")
print(f"JSON cache on disk: {CACHE.stat().st_size:,} bytes "
      f"for {len(cache['chunks'])} chunks")
for chunks in (132, 10_000, 100_000, 1_000_000):
    raw = chunks * dimension * 4
    print(f"  {chunks:>9,} chunks as float32: {raw:>13,} bytes "
          f"({raw / 1_000_000:.1f} MB)")
print(f"Double the dimension to {dimension * 2} and every row doubles. "
      "Nothing in the arithmetic says the ranking improves.")
