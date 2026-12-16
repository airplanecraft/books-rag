"""Exercise 3: every Family Health version, filtered, waiting days read out.
Book: Chapter 6, section 6.3
Run: python3 solutions/ch06/ex3_every_version.py
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2] / "ch06"))
from build_index import load_vectors
from filtered_search import QUESTION, open_store, search, version_filter, wrong_hits

store = open_store(load_vectors())
for version in ("2022", "2023", "2024", "2025", "2026"):
    hits = search(store, QUESTION, version_filter("family-health", version))
    wrong_clauses, _ = wrong_hits(hits, "family-health", version)
    top_clause = next(document for document, _ in hits
                      if document.metadata.get("clause_id") == "3.2")
    days = re.search(r"first (\d+) days", top_clause.page_content).group(1)
    print(f"{version}: wrong-version clause hits {wrong_clauses} of {len(hits)}, "
          f"Clause 3.2 waiting period {days} days")
store.client.close()
