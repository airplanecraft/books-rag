"""Machine checks for the assembled desk: repair, then verify.
Book: Chapter 15, section 15.2
Run: python3 ch15/claims_desk.py
"""
from __future__ import annotations
import re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from desk_guards import numbers_in, years_named

def conclusion_numbers(answer: dict, versions: list[str]) -> set[str]:
    """Claimed numbers, clause references and the requested years
    removed. Chapter 10 stripped the declared string instead, so a
    value parked in the version field left the year in the text to
    fail as an unclaimed number. The requested years are the fact."""
    text = re.sub(r"[Cc]lause\s+\d+\.\d+", " ", answer.get("answer", ""))
    for version in versions:
        text = text.replace(version, " ")
    return numbers_in(text)


# region: repair
def repair_versions(answer: dict, pack: list[dict],
                    versions: list[str]) -> list[str]:
    """Fix chapter 10's version-field fault, and log it. A declared
    value carrying no other year ('30 days', 'family-health 2026')
    is normalized to the requested versions, but only when every
    citation already sits in a requested version. A declared
    different year is a real error and is never repaired."""
    declared = answer.get("versions")
    if declared is None and answer.get("version") is not None:
        declared = [str(answer["version"])]  # chapter 10's old shape
    declared = [str(item) for item in declared or []]
    if sorted(declared) == sorted(versions):
        answer["versions"] = list(versions)
        return []
    cited = {str(c.get("version")) for c in answer.get("citations") or []}
    named = {year for item in declared for year in years_named(item)}
    if named - set(versions) or not cited <= set(versions):
        answer["versions"] = declared
        return []
    answer["versions"] = list(versions)
    return [f"declared versions {declared} normalized to {versions}"]
# endregion

def verify_answer(answer: dict, pack: list[dict],
                  versions: list[str]) -> list[str]:
    """Checks that failed; empty means pass. Declared versions must
    equal the requested set, citations must land in the pack, a
    compare answer must cite both versions, and every conclusion
    number must appear in a cited clause. Same check after a
    repair, a rewrite, or a human pause as before any of them."""
    failures = []
    lowered = answer.get("answer", "").lower()
    if any(phrase in lowered for phrase in
           ("claim will be paid", "claim will not be paid",
            "claim is approved", "claim is denied",
            "claim may be paid")):
        failures.append("the draft decides the claim; clause facts only")
    declared = [str(v) for v in answer.get("versions") or []]
    if sorted(declared) != sorted(versions):
        failures.append(f"declared versions {declared} are not the "
                        f"requested versions {versions}")
    citations = answer.get("citations") or []
    if answer.get("refused"):
        if citations:
            failures.append("a refused answer still carries citations")
        return failures
    if not citations:
        failures.append("an answer with no citations")
    cited_versions, cited_texts = set(), []
    for citation in citations:
        match = [item for item in pack
                 if item["product"] == citation.get("product")
                 and str(item["version"]) == str(citation.get("version"))
                 and str(item["clause_id"]) == str(citation.get("clause_id"))
                 and int(item["page"]) == int(citation.get("page", -1))]
        if not match:
            failures.append(
                f"citation {citation.get('product')} {citation.get('version')} "
                f"clause {citation.get('clause_id')} page {citation.get('page')} "
                "is not in the evidence pack")
        else:
            cited_versions.add(str(citation.get("version")))
            cited_texts.append(match[0]["text"])
    for version in versions:
        if version not in cited_versions:
            failures.append(f"no citation from version {version}")
    allowed = set().union(*(numbers_in(t) for t in cited_texts)) \
        if cited_texts else set()
    for number in sorted(conclusion_numbers(answer, versions) - allowed):
        failures.append(f"number {number} does not appear in any cited clause")
    return failures
