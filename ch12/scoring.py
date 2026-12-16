"""Scoring definitions for the 24 saved harder-question runs.
Book: Chapter 12, section 12.4
Run: python3 ch12/score_harder.py
"""
from __future__ import annotations
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from check import conclusion_numbers, numbers_in


def expected_numbers(question: dict) -> set[str]:
    numbers = set()
    for point in question["answer_points"]:
        numbers |= numbers_in(point)
    for version in question["expected_versions"]:
        numbers.discard(version)
    for clause_id in question["expected_clause_ids"]:
        numbers.discard(clause_id)
    return numbers


def class_counts(question: dict, record: dict) -> list[tuple[str, bool]]:
    """The per-class verdicts for one saved run."""
    pack_keys = {(item["version"], item["clause_id"])
                 for item in record["pack"]}
    citations = (record.get("answer") or {}).get("citations") or []
    versions, clauses = (question["expected_versions"],
                         question["expected_clause_ids"])
    if record["category"] == "cross_version_compare":
        return [
            ("compare routed to compare", record["route"] == "compare"),
            ("compare both sides in pack", all(
                any(item["version"] == v for item in record["pack"])
                for v in versions)),
            ("compare expected clause each side", all(
                (v, c) in pack_keys for v in versions for c in clauses)),
            ("compare answered, check passed",
             record["ending"] == "answered"),
            ("compare citations cover both versions", all(
                any(str(c.get("version")) == v for c in citations)
                for v in versions)),
        ]
    if record["category"] == "multi_hop":
        return [
            ("multi-hop routed to combine", record["route"] == "combine"),
            ("multi-hop expected clauses in pack", all(
                (versions[0], c) in pack_keys for c in clauses)),
            ("multi-hop answered, check passed",
             record["ending"] == "answered"),
            ("multi-hop citations cover expected", all(
                any(str(c.get("clause_id")) == clause for c in citations)
                for clause in clauses)),
        ]
    return [
        ("clarify routed to clarification", record["route"] == "clarify"),
        ("clarify no retrieval run", not record["pack"]),
        ("clarify no numeric conclusion",
         record["ending"] == "clarified" and not record.get("answer")),
    ]


def supported(citation: dict, question: dict, pages: dict) -> bool:
    """Chapter 10's citation support: expected version and clause,
    and the corpus page for that clause."""
    return (str(citation.get("version")) in question["expected_versions"]
            and str(citation.get("clause_id"))
            in question["expected_clause_ids"]
            and pages.get((str(citation.get("version")),
                           str(citation.get("clause_id"))))
            == citation.get("page"))


# region: score
def score(questions: dict, records: list[dict], pages: dict) -> dict:
    """Plain counts per class. Expected versions and clauses are
    the answer key; they were never inputs to the system."""
    counts = {}
    def bump(name: str, hit: bool) -> None:
        hit_count, total = counts.get(name, (0, 0))
        counts[name] = (hit_count + (1 if hit else 0), total + 1)
    for record in records:
        question = questions[record["id"]]
        for name, hit in class_counts(question, record):
            bump(name, hit)
        if record["category"] == "version_unknown_clarify":
            continue
        answer = record.get("answer") or {}
        for citation in answer.get("citations") or []:
            bump("citations supported (per citation)",
                 supported(citation, question, pages))
        if answer:
            claimed = conclusion_numbers(answer,
                                         question["expected_versions"])
            expected = expected_numbers(question)
            for name, total in (("number precision", len(claimed)),
                                ("number coverage", len(expected))):
                hit, seen = counts.get(name, (0, 0))
                counts[name] = (hit + len(claimed & expected), seen + total)
    answerable = [r for r in records
                  if r["category"] != "version_unknown_clarify"]
    retried = [r for r in answerable if r["retries"]]
    counts["first grade failed"] = (
        sum(1 for r in answerable if r["attempts"][0]["failures"]),
        len(answerable))
    counts["rewrites attempted"] = (
        sum(r["retries"] for r in answerable), len(answerable))
    counts["recovered after a rewrite"] = (
        sum(1 for r in retried if not r["attempts"][-1]["failures"]),
        len(retried))
    counts["refused at the retry limit"] = (
        sum(1 for r in answerable if r["ending"] == "refused"
            and r["attempts"][-1]["failures"]), len(answerable))
    return counts
# endregion
