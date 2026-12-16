"""Exercise 3: check the FAQ limit against each version's wording.
Book: Chapter 2, section 2.8
Run: python3 solutions/ch02/ex3_faq_check.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2] / "ch02"))
from corpus_manifest import load_corpus

corpus = load_corpus()
faq = next(d for d in corpus["supporting_documents"] if d["doc_type"] == "faq")
stated = faq["key_facts"]["annual_limit_usd_stated"]
for clause in corpus["clauses"]:
    if clause["product"] == "family-health" and clause["clause_id"] == "4.1":
        limit = clause["key_facts"]["annual_limit_usd"]
        print(clause["version"], limit, "FAQ matches" if limit == stated else "FAQ is stale")
