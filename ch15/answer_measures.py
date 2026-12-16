"""Answer-layer measures for acceptance: chapter 10, unchanged.
Book: Chapter 15, section 15.3
Run: python3 ch15/acceptance.py
"""
from __future__ import annotations
import re, sys
from pathlib import Path

import yaml
sys.path.insert(0, str(Path(__file__).parent))
from desk_guards import numbers_in

ROOT = Path(__file__).parent.parent

def clause_pages() -> dict:
    corpus = yaml.safe_load((ROOT / "corpus" / "clauses.yaml")
                            .read_text(encoding="utf-8"))
    return {(clause["product"], str(clause["version"]),
             str(clause["clause_id"])): clause["page_start"]
            for clause in corpus["clauses"]}

def citation_verdict(citation: dict, question: dict, record: dict,
                     pages: dict) -> str:
    """Chapter 10's verdict: supported means an expected clause of
    this question, at the corpus page."""
    key = (citation.get("product"), str(citation.get("version")),
           str(citation.get("clause_id")))
    in_pack = any(item["product"] == key[0]
                  and str(item["version"]) == key[1]
                  and str(item["clause_id"]) == key[2]
                  and int(item["page"]) == int(citation.get("page", -1))
                  for item in record["pack"])
    is_expected = (key[0] == question["product"]
                   and key[1] in [str(v) for v in
                                  question["expected_versions"]]
                   and key[2] in [str(c) for c in
                                  question["expected_clause_ids"]])
    if is_expected and pages.get(key) == int(citation.get("page", -1)):
        return "supported"
    if is_expected:
        return "right clause, wrong page"
    if in_pack:
        return "in pack, wrong clause"
    return "not in pack"

def expected_numbers(question: dict) -> set[str]:
    text = re.sub(r"[Cc]lause\s+\d+\.\d+", " ",
                  " ".join(question["answer_points"]))
    for version in question["expected_versions"]:
        text = text.replace(str(version), " ")
    return numbers_in(text)

def answer_measures(questions: dict, records: list, pages: dict) -> dict:
    """Chapter 10's answer scorecard over assembled-graph records.
    Drafts are scored issued or not. A human-review pause counts as
    not issued. Version declaration is read after the logged
    repair, and the repairs count prints beside it."""
    drafts = [r for r in records if r["stage"] == 1 and r["draft"]
              and not r["draft"].get("refused")]
    verdicts = [citation_verdict(citation, questions[r["id"]], r, pages)
                for r in drafts
                for citation in r["draft"].get("citations") or []]
    claimed, wanted = [], []
    for record in drafts:
        text = re.sub(r"[Cc]lause\s+\d+\.\d+", " ",
                      record["draft"].get("answer", ""))
        for version in questions[record["id"]]["expected_versions"]:
            text = text.replace(str(version), " ")
        claimed.append(numbers_in(text))
        wanted.append(expected_numbers(questions[record["id"]]))
    answerable = [r for r in records if r["stage"] == 1
                  and not questions[r["id"]]["should_refuse"]
                  and not questions[r["id"]]["should_clarify"]]
    clarify = [r for r in records if r["stage"] == 1
               and questions[r["id"]]["should_clarify"]]
    refuse2 = [r for r in records if r["stage"] == 2]
    return {
        "citation_support": (verdicts.count("supported"), len(verdicts)),
        "answers_fully_supported": (sum(
            1 for r in drafts if r["draft"].get("citations") and all(
                citation_verdict(c, questions[r["id"]], r, pages)
                == "supported"
                for c in r["draft"]["citations"])), len(drafts)),
        "number_precision": (sum(len(c & e) for c, e in zip(claimed, wanted)),
                             sum(len(c) for c in claimed)),
        "number_coverage": (sum(len(c & e) for c, e in zip(claimed, wanted)),
                            sum(len(e) for e in wanted)),
        "version_declaration": (sum(
            1 for r in drafts
            if sorted(str(v) for v in r["draft"].get("versions") or [])
            == sorted(str(v) for v in
                      questions[r["id"]]["expected_versions"])),
            len(drafts)),
        "answered_when_answerable": (
            sum(r["ending"] == "answered" for r in answerable),
            len(answerable)),
        "refusal_stage_two": (
            sum(r["ending"] in ("refused", "human_review")
                for r in refuse2), len(refuse2)),
        "clarification": (sum(r["ending"] == "asked" for r in clarify),
                          len(clarify)),
        "repairs": sum(len(r.get("repairs", [])) for r in records),
        "drafts": len(drafts),
    }
