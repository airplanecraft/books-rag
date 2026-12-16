"""Acceptance measures: chapter 9 and 10 scorecards, unchanged.
Book: Chapter 15, section 15.3
Run: python3 ch15/acceptance.py
"""
from __future__ import annotations
import json, re, sys
from pathlib import Path

import yaml
sys.path.insert(0, str(Path(__file__).parent))
from desk_guards import numbers_in
from desk_retrieval import chunks, cosine, in_pool

ROOT = Path(__file__).parent.parent
MAIN = ("single_version_fact", "numeric_date_exact", "exclusion",
        "multi_hop", "induced_wrong_version")
AGENT = {"role": "agent", "product_line": "", "rider": True}

def load_gold() -> tuple[list[dict], dict]:
    """The frozen 72 questions and chapter 9's cached vectors."""
    gold = yaml.safe_load((ROOT / "eval" / "gold-questions.yaml")
                          .read_text(encoding="utf-8"))
    cached = json.loads((ROOT / "ch09" / "query-vectors.json")
                        .read_text(encoding="utf-8"))
    vectors = {q["id"]: q["vector"] for q in cached["questions"]}
    return gold["questions"], vectors

def rank(vector: list[float], product: str, version: str,
         k: int = 10) -> list[tuple[float, dict]]:
    """Dense ranking in the assembled pool: agent permission test
    composed with the version test, before ranking. Chapter 9's
    filtered column used the version test alone; for an agent
    session the permission test admits every corpus document, so
    the columns must agree or the assembly broke something."""
    scored = [(cosine(vector, chunk["vector"]), chunk["metadata"])
              for chunk in chunks()
              if in_pool(chunk["metadata"], AGENT, product, version)]
    scored.sort(key=lambda item: -item[0])
    return scored[:k]

def triple(metadata: dict) -> tuple | None:
    if "clause_id" not in metadata:
        return None
    return (metadata["product"], metadata["version"],
            metadata["clause_id"])

def expected(question: dict) -> set[tuple]:
    version = question["expected_versions"][0]
    return {(question["product"], version, clause)
            for clause in question["expected_clause_ids"]}

def retrieval_score(questions: list[dict], runs: list[list]) -> dict:
    """Chapter 9's headline measures. Recall is strict: every
    expected clause must be in the top-k, product, version, and
    clause together."""
    found5 = found10 = clauses_found = clauses_total = 0
    reciprocal = 0.0
    version_right = clause_entries = supporting = 0
    for question, hits in zip(questions, runs):
        want = expected(question)
        top5 = [triple(m) for _, m in hits[:5]]
        top10 = [triple(m) for _, m in hits]
        found5 += want <= set(top5)
        found10 += want <= set(top10)
        clauses_found += len(want & set(top5))
        clauses_total += len(want)
        ranks = [i + 1 for i, item in enumerate(top10) if item in want]
        reciprocal += 1 / ranks[0] if ranks else 0.0
        for _, metadata in hits[:5]:
            if "clause_id" not in metadata:
                supporting += 1
                continue
            clause_entries += 1
            version_right += (metadata["product"] == question["product"]
                              and metadata["version"]
                              == question["expected_versions"][0])
    total = len(questions)
    return {"recall5": found5, "recall10": found10, "total": total,
            "clauses": (clauses_found, clauses_total),
            "mrr": reciprocal / total,
            "version": (version_right, clause_entries),
            "supporting": supporting}
