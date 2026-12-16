"""Exercise 2: the Chinese waiting period question, with and without the filter.
Book: Chapter 6, section 6.3
Run: python3 solutions/ch06/ex2_chinese_question.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2] / "ch06"))
from filtered_search import describe, open_store, search, version_filter, wrong_hits
from build_index import load_vectors

QUESTION = "等待期是多久？投保后多久开始生效？"
store = open_store(load_vectors())
for title, payload_filter in (("No filter", None),
                              ("Filter first: family-health, version 2024",
                               version_filter("family-health", "2024"))):
    hits = search(store, QUESTION, payload_filter)
    print(title)
    for rank, (document, score) in enumerate(hits, start=1):
        print(f"  {rank:>2}. {score:.3f}  {describe(document.metadata)}")
    wrong_clauses, wrong_supporting = wrong_hits(hits, "family-health", "2024")
    print(f"  wrong-version clause hits: {wrong_clauses} of {len(hits)}; "
          f"supporting hits not applying to 2024: {wrong_supporting}")
store.client.close()
