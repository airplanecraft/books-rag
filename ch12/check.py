"""Machine checks for harder questions: citations, guards, no relaxing.
Book: Chapter 12, section 12.3
Run: python3 ch12/compare_versions.py
"""
from __future__ import annotations
import re

YEAR = re.compile(r"\b(202[2-6])\b")


def years_named(text: str) -> list[str]:
    """Version years named in a question, in order, duplicates removed."""
    years = []
    for year in YEAR.findall(text):
        if year not in years:
            years.append(year)
    return years


def numbers_in(text: str) -> set[str]:
    """Numbers as whole tokens, commas and percent signs removed.
    Token matching matters: 30 must not pass inside 300,000."""
    return {token.rstrip("%").replace(",", "").rstrip(".")
            for token in re.findall(r"\d[\d,]*(?:\.\d+)?%?", text)}


def conclusion_numbers(answer: dict, versions: list[str]) -> set[str]:
    """Numbers the conclusion claims. Clause references and the
    version years name the source, not money or days."""
    text = re.sub(r"[Cc]lause\s+\d+\.\d+", " ", answer.get("answer", ""))
    for version in versions:
        text = text.replace(version, " ")
    return numbers_in(text)


# region: guards
def guard_rewrite(original: str, previous: str, rewritten: str) -> list[str]:
    """A rewrite may change the wording, never the facts. The years
    named must be unchanged, no number may appear that the original
    question did not carry, and the rewrite must differ from the
    query it replaces. A failed guard spends the retry."""
    failures = []
    if years_named(rewritten) != years_named(original):
        failures.append("the rewrite changed the version year(s)")
    new_numbers = numbers_in(rewritten) - numbers_in(original)
    if new_numbers:
        failures.append("the rewrite added number(s): "
                        + ", ".join(sorted(new_numbers)))
    if rewritten.strip().lower() == previous.strip().lower():
        failures.append("the rewrite repeats the previous query")
    if not rewritten.strip():
        failures.append("the rewrite is empty")
    return failures


def guard_subquestion(original: str, subquestion: str,
                      version: str) -> list[str]:
    """A sub-question may split the question, never extend it. It
    must name no year but the applicable version, and no number the
    original question did not carry."""
    failures = []
    if set(years_named(subquestion)) - {version}:
        failures.append("the sub-question names another version")
    new_numbers = numbers_in(subquestion) - numbers_in(original)
    if new_numbers:
        failures.append("the sub-question added number(s): "
                        + ", ".join(sorted(new_numbers)))
    return failures
# endregion


# region: verify
def verify_answer(answer: dict, pack: list[dict],
                  versions: list[str]) -> list[str]:
    """Checks that failed; empty means pass. Declared versions must
    equal the requested set, citations must land in the pack, a
    compare answer must cite both versions, numbers must appear in
    a cited clause. Same check after a retry as before it."""
    failures = []
    declared = [str(version) for version in answer.get("versions") or []]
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
    allowed = set().union(*(numbers_in(t) for t in cited_texts)) if cited_texts else set()
    for number in sorted(conclusion_numbers(answer, versions) - allowed):
        failures.append(f"number {number} does not appear in any cited clause")
    return failures
# endregion
