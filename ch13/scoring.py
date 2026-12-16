"""Chapter 9 measures and the update gate, unchanged definitions.
Book: Chapter 13, section 13.4
Run: python3 ch13/regression_check.py
"""
from __future__ import annotations
from collections import Counter
from corpus import chunk_key
from pack import rank

def score(questions: list[dict], points: list[dict],
          vectors: dict) -> dict:
    """Chapter 9's measures, unchanged: strict recall@5, MRR, and
    version accuracy over top-5 clause entries."""
    found = 0
    reciprocal = 0.0
    version_right = clause_entries = 0
    for question in questions:
        version = question["expected_versions"][0]
        want = {(question["product"], version, clause)
                for clause in question["expected_clause_ids"]}
        hits = rank(vectors[question["id"]], points,
                    question["product"], version, k=10)
        triples = [(m["product"], m.get("version"), m.get("clause_id"))
                   for _, m in ( (s, p["metadata"]) for s, p in hits)]
        found += want <= set(triples[:5])
        ranks = [i + 1 for i, item in enumerate(triples) if item in want]
        reciprocal += 1 / ranks[0] if ranks else 0.0
        for _, point in hits[:5]:
            metadata = point["metadata"]
            if "clause_id" not in metadata:
                continue
            clause_entries += 1
            version_right += (metadata["product"] == question["product"]
                              and metadata["version"] == version)
    total = len(questions)
    return {"recall5": found, "total": total,
            "mrr": reciprocal / total,
            "version": (version_right, clause_entries)}

def show(label: str, result: dict) -> str:
    right, entries = result["version"]
    percent = 100 * right / entries if entries else 0
    return (f"{label:<22} recall@5 {result['recall5']}/{result['total']}"
            f"  MRR {result['mrr']:.3f}  version accuracy "
            f"{right}/{entries} ({percent:.0f}%)")

# region: gate
def gate(candidate: list[dict], expected_points: int, old_before: dict,
         old_after: dict, probes_ok: bool) -> list[str]:
    """Chapter 10's regression gate applied to an index update:
    counts and unique keys first, then old measures no worse than
    before, then the fixed probes. Any failure blocks promotion."""
    failures = []
    if len(candidate) != expected_points:
        failures.append(f"point count {len(candidate)} "
                        f"!= {expected_points}")
    keys = Counter(chunk_key(p["metadata"]) for p in candidate
                   if "clause_id" in p["metadata"])
    for key, count in sorted(keys.items()):
        if count > 1:
            failures.append(f"duplicate key {key} x{count}")
    if old_after["recall5"] < old_before["recall5"]:
        failures.append("old recall@5 fell")
    if old_after["mrr"] < old_before["mrr"] - 1e-9:
        failures.append("old MRR fell")
    if old_after["version"] != old_before["version"]:
        failures.append("old version accuracy moved")
    if not probes_ok:
        failures.append("a fixed probe cited the wrong clause")
    return failures
# endregion

