"""Per-answer citation verdicts for the recorded answer set.
Book: Chapter 10, section 10.3
Run: python3 ch10/check_citations.py
"""
from __future__ import annotations
import os, sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
RECORDING = ROOT / "recordings" / "ch10-check-citations.txt"
if __name__ == "__main__" and os.environ.get("OFFLINE") == "1":
    print(RECORDING.read_text(encoding="utf-8"), end=""); sys.exit(0)

sys.path.insert(0, str(Path(__file__).parent))
from scoring import citation_verdict, drafted, load_all


def demo() -> str:
    questions, records, pages = load_all()
    lines = ["One verdict per citation, against the gold answer key.",
             "Supported: expected clause, expected version, corpus page.", ""]
    counts: dict[str, int] = {}
    for record in drafted(records):
        question = questions[record["id"]]
        expected = ", ".join(f"{v} clause {c}" for v in
                             question["expected_versions"]
                             for c in question["expected_clause_ids"])
        citations = record["draft"].get("citations") or []
        if not citations:
            lines.append(f"{record['id']} {record['route']}; expected "
                         f"{expected}; no citations drafted")
            counts["no citations"] = counts.get("no citations", 0) + 1
        for citation in citations:
            verdict = citation_verdict(citation, question, record, pages)
            counts[verdict] = counts.get(verdict, 0) + 1
            lines.append(f"{record['id']} {record['route']}; expected "
                         f"{expected}; cited {citation.get('version')} "
                         f"clause {citation.get("clause_id")} p"
                         f"{citation.get('page')}: {verdict}")
    lines += ["", "Verdicts: " + ", ".join(
        f"{name} {count}" for name, count in sorted(counts.items())) + "."]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    output = demo(); print(output, end="")
    if "--record" in sys.argv:
        RECORDING.parent.mkdir(parents=True, exist_ok=True)
        RECORDING.write_text(output, encoding="utf-8")
        print(f"[recorded to {RECORDING.name}]")
