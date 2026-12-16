"""Load the frozen gold set and cached vectors for Chapter 11.
Book: Chapter 11, section 11.4
Run: python3 ch11/hybrid_search.py
"""
from __future__ import annotations
import json, math
from pathlib import Path
import yaml
ROOT = Path(__file__).parent.parent
MAIN = ("single_version_fact", "numeric_date_exact", "exclusion",
        "multi_hop", "induced_wrong_version")

def load() -> tuple[list[dict], list[dict], dict]:
    """The 50 scored questions, all 132 chunks, cached vectors.
    Same data and denominators as Chapter 9; nothing re-embedded."""
    gold = yaml.safe_load((ROOT / "eval" / "gold-questions.yaml")
                          .read_text(encoding="utf-8"))
    questions = [q for q in gold["questions"]
                 if q["category"] in MAIN]
    chunks = json.loads((ROOT / "ch05" / "embeddings.json")
                        .read_text(encoding="utf-8"))["chunks"]
    cached = json.loads((ROOT / "ch09" / "query-vectors.json")
                        .read_text(encoding="utf-8"))
    vectors = {q["id"]: q["vector"] for q in cached["questions"]}
    return questions, chunks, vectors

def in_pool(metadata: dict, product: str, version: str) -> bool:
    """Chapter 6's filter as a pool test, unchanged from Chapter 9:
    right product, and the clause version matches or a supporting
    document lists the version in applies_to_versions."""
    if metadata["product"] != product:
        return False
    return (metadata.get("version") == version
            or version in metadata.get("applies_to_versions", []))

def pool(question: dict, chunks: list[dict]) -> list[dict]:
    """The version-filtered pool. Every ranking in this chapter
    happens inside it."""
    return [chunk for chunk in chunks
            if in_pool(chunk["metadata"], question["product"],
                       question["expected_versions"][0])]

def tie_break(metadata: dict) -> tuple:
    name = metadata.get("clause_id") or metadata["doc_id"]
    return (metadata["product"], metadata.get("version", ""), name)

def dense_rank(vector: list[float],
               chunks: list[dict]) -> list[dict]:
    """Cosine ranking of the given chunks, best first. Chapter 5's
    measure over cached vectors; the caller passes the pool."""
    length = math.sqrt(sum(v * v for v in vector))
    scored = []
    for chunk in chunks:
        other = chunk["vector"]
        score = (sum(a * b for a, b in zip(vector, other)) / length
                 / math.sqrt(sum(b * b for b in other)))
        scored.append((-score, tie_break(chunk["metadata"]), chunk))
    scored.sort(key=lambda item: item[:2])
    return [item[2] for item in scored]

def triple(metadata: dict) -> tuple | None:
    if "clause_id" not in metadata: return None
    return (metadata["product"], metadata["version"],
            metadata["clause_id"])

def expected(question: dict) -> set[tuple]:
    version = question["expected_versions"][0]
    return {(question["product"], version, clause)
            for clause in question["expected_clause_ids"]}

def failures(questions: list[dict],
             runs: list[list[dict]]) -> list[str]:
    """Named strict recall@5 misses: question, missing clause,
    and its rank in the top-10 when present."""
    lines = []
    for question, hits in zip(questions, runs):
        want = sorted(expected(question))
        top5 = [triple(c["metadata"]) for c in hits[:5]]
        top10 = [triple(c["metadata"]) for c in hits[:10]]
        missing = [item for item in want if item not in top5]
        if not missing:
            continue
        target = missing[0]
        where = (f"rank {top10.index(target) + 1} in top-10"
                 if target in top10 else "absent from top-10")
        lines.append(f"  {question['id']} missing clause "
                     f"{target[2]} ({where})")
    return lines

def percent(part: int, whole: int) -> str:
    return f"{part}/{whole} ({100 * part / whole:.0f}%)"
