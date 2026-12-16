"""Check structured answers against the evidence pack, by machine.
Book: Chapter 8, section 8.4
Run: python3 ch08/verify_citations.py
"""
from __future__ import annotations
import os, re, sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
RECORDING = ROOT / "recordings" / "ch08-verify-citations.txt"
WORDING_AUTHORITIES = ("policy", "endorsement")

# region: numbers
def numbers_in(text: str) -> set[str]:
    """Numbers as whole tokens, commas and percent signs removed.
    Token matching matters: 30 must not pass because the text
    contains 300,000, and 500 must not pass inside 1,500."""
    return {token.rstrip("%").replace(",", "").rstrip(".")
            for token in re.findall(r"\d[\d,]*(?:\.\d+)?%?", text)}

def conclusion_numbers(answer: dict) -> set[str]:
    """Numbers the conclusion claims. Clause references (Clause 3.2)
    and the version year name the source, not money or days, so
    they are removed before checking."""
    text = re.sub(r"[Cc]lause\s+\d+\.\d+", " ", answer.get("answer", ""))
    return numbers_in(text.replace(str(answer.get("version", "")), " "))
# endregion

# region: verify
def verify_answer(answer: dict, pack: list[dict], version: str) -> list[str]:
    """Return the checks that failed; an empty list means pass.
    Each citation must land on a pack item with the same product,
    version, clause, and page, from the wording itself. Each number
    in the conclusion must appear in a cited clause. The declared
    version must be the applicable version."""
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
        elif match[0]["authority"] not in WORDING_AUTHORITIES:
            failures.append(f"citation clause {citation.get('clause_id')} points "
                            f"at a {match[0]['authority']} source, not the wording")
        else:
            cited_texts.append(match[0]["text"])
    allowed = set().union(*(numbers_in(text) for text in cited_texts)) if cited_texts else set()
    for number in sorted(conclusion_numbers(answer) - allowed):
        failures.append(f"number {number} does not appear in any cited clause")
    return failures
# endregion

def demo_pack() -> list[dict]:
    """A Family Health 2024 pack assembled by hand for this demo,
    clause texts shortened to their first sentence. The FAQ item is
    included on purpose: assembly keeps it out in answer_graph.py,
    and this check is the second lock."""
    base = {"product": "family-health", "version": "2024", "authority": "policy"}
    return [
        {**base, "clause_id": "3.2", "page": 5, "text": "We do not pay for treatment of an illness that first shows symptoms, is first diagnosed, or is first treated during the first 60 days after the policy start date."},
        {**base, "clause_id": "4.1", "page": 6, "text": "The most we will pay for all eligible treatment for one insured person in one policy year is USD 300,000."},
        {**base, "clause_id": "4.3", "page": 7, "text": "You pay the first USD 500 of eligible expenses for each insured person in each policy year."},
        {"product": "family-health", "version": "2024", "clause_id": "faq", "page": 1, "authority": "faq", "text": "What is the annual limit? The annual limit is USD 200,000 for each insured person."},
    ]

def cite(clause_id: str, page: int, version: str = "2024") -> dict:
    return {"product": "family-health", "version": version, "clause_id": clause_id, "page": page}

def answer(text: str, citations: list, version: str = "2024", refused: bool = False) -> dict:
    return {"version": version, "answer": text, "citations": citations, "refused": refused}

def demo() -> str:
    waiting = "Under the {v} version, the illness waiting period is {d} days."
    limit = "Under the 2024 version, the annual limit is USD 200,000."
    refused = "The evidence does not answer this question."
    cases = [
        ("Good answer: 60 days, cited to clause 3.2", answer(waiting.format(v=2024, d=60), [cite("3.2", 5)])),
        ("Wrong version cited: 30 days, cited to 2025 clause 3.2", answer(waiting.format(v=2024, d=30), [cite("3.2", 5, "2025")])),
        ("Stale amount: USD 200,000, cited to clause 4.1", answer(limit, [cite("4.1", 6)])),
        ("Number from another version: 30 days, cited to clause 3.2", answer(waiting.format(v=2024, d=30), [cite("3.2", 5)])),
        ("Declared version 2025 over 2024 citations", answer(waiting.format(v=2025, d=60), [cite("3.2", 5)], "2025")),
        ("FAQ cited as the authority for the annual limit", answer(limit, [cite("faq", 1)])),
        ("Refusal with no citations", answer(refused, [], refused=True)),
        ("Refusal still carrying a citation", answer(refused, [cite("3.2", 5)], refused=True)),
    ]
    lines = ["Evidence pack: family-health 2024 clause 3.2 page 5, clause 4.1 page 6,",
             "clause 4.3 page 7, and the FAQ page (kept in to test the second lock).", ""]
    for title, structured in cases:
        failures = verify_answer(structured, demo_pack(), "2024")
        lines.append(f"{'PASS' if not failures else 'FAIL'}  {title}")
        lines += [f"      caught: {failure}" for failure in failures]
    return "\n".join(lines) + "\n"

if __name__ == "__main__":
    if os.environ.get("OFFLINE") == "1":
        print(RECORDING.read_text(encoding="utf-8"), end="")
    else:
        output = demo(); print(output, end="")
        if "--record" in sys.argv:
            RECORDING.parent.mkdir(parents=True, exist_ok=True)
            RECORDING.write_text(output, encoding="utf-8")
            print(f"[recorded to {RECORDING.name}]")
