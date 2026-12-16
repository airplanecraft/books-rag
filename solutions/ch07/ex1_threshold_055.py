"""Exercise 1: the filtered threshold at 0.55, between the recorded cuts.
Book: Chapter 7, section 7.5
Run: python3 solutions/ch07/ex1_threshold_055.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2] / "ch07"))
from version_retriever import build_store, count_hits, load_data, version_filter

chunks, vectors, questions = load_data()
store = build_store(chunks, vectors)
for threshold in (0.50, 0.55, 0.60):
    found = wrong = returned = empty = 0
    for question in questions:
        hits = store.similarity_search_with_score(
            question["question"], k=10,
            filter=version_filter(question["product"], question["version"]))
        documents = [d for d, score in hits if score >= threshold]
        hit, bad = count_hits(documents, question)
        found += hit; wrong += bad; returned += len(documents)
        empty += not documents
    print(f"filter, keep score >= {threshold:.2f}: expected found {found} "
          f"of {len(questions)}, wrong hits {wrong}, returned {returned}, "
          f"empty {empty}")
store.client.close()
