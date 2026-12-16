"""Exercise 1: the waiting period question, filtered to 2025.
Book: Chapter 6, section 6.3
Run: python3 solutions/ch06/ex1_filter_2025.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2] / "ch06"))
from build_index import build_store, chunks_with_payload, load_corpus, load_vectors
from filtered_search import QUESTION, describe, open_store, search, version_filter, wrong_hits

vectors = load_vectors()
store = open_store(vectors)
try:
    hits = search(store, QUESTION, version_filter("family-health", "2025"))
except Exception:
    store.client.close()
    build_store(chunks_with_payload(load_corpus()), vectors).client.close()
    store = open_store(vectors)
    hits = search(store, QUESTION, version_filter("family-health", "2025"))
for rank, (document, score) in enumerate(hits, start=1):
    print(f"{rank:>2}. {score:.3f}  {describe(document.metadata)}")
wrong_clauses, wrong_supporting = wrong_hits(hits, "family-health", "2025")
print(f"wrong-version clause hits: {wrong_clauses} of {len(hits)}; "
      f"supporting hits not applying to 2025: {wrong_supporting}")
store.client.close()
