"""Score recorded answers against the gold subset, by machine.
Book: Chapter 10, section 10.3
Run: python3 ch10/score_answers.py
"""
from __future__ import annotations
import json, re, sys, yaml
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

ROOT = Path(__file__).parent.parent
HERE = Path(__file__).parent
from check import conclusion_numbers, numbers_in




def load_all() -> tuple[dict, list, dict]:
    """Gold subset, recorded answers, and corpus clause pages.
    Scoring reads saved files only, so it runs anywhere, offline."""
    gold = yaml.safe_load((HERE / "gold_subset.yaml").read_text("utf-8"))
    questions = {q["id"]: q for q in gold["questions"]}
    records = json.loads((HERE / "answers.json").read_text("utf-8"))["records"]
    corpus = yaml.safe_load((ROOT / "corpus" / "clauses.yaml").read_text("utf-8"))
    pages = {(clause["product"], str(clause["version"]),
              str(clause["clause_id"])): clause["page_start"]
             for clause in corpus["clauses"]}
    return questions, records, pages


# region: verdict
def citation_verdict(citation: dict, question: dict, record: dict,
                     pages: dict) -> str:
    """One citation, one verdict. Supported means the cited clause is
    an expected clause of this question, at the corpus page. Inside
    the pack is a weaker fact and is named as such."""
    key = (citation.get("product"), str(citation.get("version")),
           str(citation.get("clause_id")))
    in_pack = any(item["product"] == key[0]
                  and str(item["version"]) == key[1]
                  and str(item["clause_id"]) == key[2]
                  and int(item["page"]) == int(citation.get("page", -1))
                  for item in record["pack"])
    expected = (key[0] == question["product"]
                and key[1] in [str(v) for v in question["expected_versions"]]
                and key[2] in [str(c) for c in question["expected_clause_ids"]])
    if expected and pages.get(key) == int(citation.get("page", -1)):
        return "supported"
    if expected:
        return "right clause, wrong page"
    if in_pack:
        return "in pack, wrong clause"
    return "not in pack"
# endregion


# region: expected-numbers
def expected_numbers(question: dict) -> set[str]:
    """Numbers in the answer points, version years and clause
    references removed: those name the source, not the claim."""
    text = re.sub(r"[Cc]lause\s+\d+\.\d+", " ",
                  " ".join(question["answer_points"]))
    for version in question["expected_versions"]:
        text = text.replace(str(version), " ")
    return numbers_in(text)


# endregion

# region: drafted
def drafted(records: list) -> list:
    """Non-refused drafts, issued or not. Failed drafts are scored
    too: hiding them would flatter every measure."""
    return [r for r in records if r["stage"] == 1 and r["draft"]
            and not r["draft"].get("refused")]

# endregion

# region: measures
def measures(questions: dict, records: list, pages: dict) -> dict:
    """The answer-layer scorecard, as counts with denominators."""
    drafts = drafted(records)
    verdicts = [citation_verdict(citation, questions[r["id"]], r, pages)
                for r in drafts for citation in r["draft"].get("citations") or []]
    # Strip the applicable version year, not the declared field, so
    # an answer value parked in that field stays a claimed number.
    claimed = []
    for r in drafts:
        text = re.sub(r"[Cc]lause\s+\d+\.\d+", " ", r["draft"].get("answer", ""))
        for version in questions[r["id"]]["expected_versions"]:
            text = text.replace(str(version), " ")
        claimed.append(numbers_in(text))
    expected = [expected_numbers(questions[r["id"]]) for r in drafts]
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
                citation_verdict(c, questions[r["id"]], r, pages) == "supported"
                for c in r["draft"]["citations"])), len(drafts)),
        "number_precision": (sum(len(c & e) for c, e in zip(claimed, expected)),
                             sum(len(c) for c in claimed)),
        "number_coverage": (sum(len(c & e) for c, e in zip(claimed, expected)),
                            sum(len(e) for e in expected)),
        "version_declaration": (
            sum(1 for r in drafts if str(r["draft"].get("version"))
                in [str(v) for v in questions[r["id"]]["expected_versions"]]),
            len(drafts)),
        "answered_when_answerable": (
            sum(r["route"] == "answered" for r in answerable), len(answerable)),
        "refusal_stage_two": (
            sum(r["route"] == "refused" for r in refuse2), len(refuse2)),
        "clarification": (sum(r["route"] == "asked" for r in clarify), len(clarify)),
    }
# endregion
