"""Print the corpus inventory and prove the unique clause key.
Book: Chapter 2, section 2.2
Run: python3 ch02/corpus_manifest.py
"""

from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

import yaml

CORPUS_FILE = Path(__file__).parent.parent / "corpus" / "clauses.yaml"


def load_corpus() -> dict:
    return yaml.safe_load(CORPUS_FILE.read_text(encoding="utf-8"))


# region: inventory
def inventory_lines(corpus: dict) -> list[str]:
    lines = ["Corpus inventory (12 documents):"]
    for document in corpus["documents"]:
        lines.append(
            f"  {document['product']:<14} {str(document['version']):<9} "
            f"{document['effective_from']} to {document['effective_to']}  "
            f"{document['status']:<11} {document['doc_type']:<15} "
            f"clauses={document['clauses']}"
        )
    clauses = corpus["clauses"]
    by_product = Counter(clause["product"] for clause in clauses)
    lines.append(
        f"Clauses: {len(clauses)} total "
        f"(family-health {by_product['family-health']}, "
        f"trip-safe {by_product['trip-safe']}, "
        f"home-guard {by_product['home-guard']})"
    )
    lines.append(f"Supporting documents: {len(corpus['supporting_documents'])}")
    return lines
# endregion


# region: unique-key
def unique_key_lines(corpus: dict) -> list[str]:
    clauses = corpus["clauses"]
    keys = {
        (clause["product"], clause["version"], clause["clause_id"])
        for clause in clauses
    }
    assert len(keys) == len(clauses), "unique key must hold"
    lines = [f"Unique keys product+version+clause_id: "
             f"{len(keys)} of {len(clauses)}"]
    by_clause_id = Counter(clause["clause_id"] for clause in clauses)
    lines.append(
        f"Clause 3.2 appears {by_clause_id['3.2']} times across products")
    for clause in clauses:
        if clause["clause_id"] == "3.2" and clause["product"] == "trip-safe":
            days = clause["key_facts"]["illness_waiting_days"]
            lines.append(
                f"  trip-safe {clause['version']} §3.2: "
                f"waiting period {days} days")
            break
    for clause in clauses:
        if clause["clause_id"] == "4.1" and clause["product"] == "home-guard":
            limit = clause["key_facts"]["dwelling_limit_usd"]
            lines.append(
                f"  home-guard {clause['version']} §4.1: "
                f"dwelling limit USD {limit:,}")
    lines.append(
        "Clause number alone is not a key. Product and version come first.")
    return lines
# endregion


def demo() -> str:
    corpus = load_corpus()
    lines = inventory_lines(corpus) + [""] + unique_key_lines(corpus)
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    output = demo()
    print(output, end="")
    if "--record" in sys.argv:
        path = Path(__file__).parent.parent / "recordings" / "ch02-manifest.txt"
        path.write_text(output, encoding="utf-8")
        print(f"[recorded to {path.name}]")
