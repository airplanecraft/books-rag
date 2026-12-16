"""Chapter 8's citation machine check, carried into this chapter.
Book: Chapter 10, section 10.3
Run: python3 ch10/check_citations.py
"""
from __future__ import annotations
import re


# region: numbers
def numbers_in(text: str) -> set[str]:
    """Numbers as whole tokens, commas and percent signs removed."""
    return {token.rstrip("%").replace(",", "").rstrip(".")
            for token in re.findall(r"\d[\d,]*(?:\.\d+)?%?", text)}


def conclusion_numbers(answer: dict) -> set[str]:
    """Numbers the conclusion claims; clause references and the
    version year name the source, so they are removed first."""
    text = re.sub(r"[Cc]lause\s+\d+\.\d+", " ", answer.get("answer", ""))
    return numbers_in(text.replace(str(answer.get("version", "")), " "))

# endregion

# region: verify
def verify_answer(answer: dict, pack: list, version: str) -> list[str]:
    """Chapter 8's machine check: citations inside the pack, numbers
    inside the cited clauses, declared version the applicable one."""
    failures = []
    if str(answer.get("version", "")) != version:
        failures.append(f"declared version {answer.get('version')!r} is "
                        f"not the applicable version {version!r}")
    citations = answer.get("citations") or []
    if answer.get("refused"):
        if citations:
            failures.append("a refused answer still carries citations")
        return failures
    if not citations:
        failures.append("an answer with no citations")
    cited_texts = []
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
            cited_texts.append(match[0]["text"])
    allowed = set().union(*(numbers_in(t) for t in cited_texts)) if cited_texts else set()
    for number in sorted(conclusion_numbers(answer) - allowed):
        failures.append(f"number {number} does not appear in any cited clause")
    return failures
# endregion
