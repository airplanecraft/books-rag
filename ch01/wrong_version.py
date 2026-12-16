"""The right question, answered from the wrong version, then filtered.
Book: Chapter 1, section 1.5
Run: python ch01/wrong_version.py
"""

# Two versions of the same clause are hand-loaded below. The texts are
# identical except for one number. Watch what happens with and without a
# version filter.
#
# Run from the repository root:  python ch01/wrong_version.py
# Also save the recording:       python ch01/wrong_version.py --record

from __future__ import annotations

import sys
from pathlib import Path

from common import Clause, answer_top, retrieve

# Family Health §3.2, illness waiting period. Fictional corpus; the two
# versions differ only in the number of days.
# region: clauses
CLAUSES = [
    Clause(
        product="family-health",
        version="2023",
        clause_id="3.2",
        page=5,
        text=(
            "We do not pay for treatment of an illness that first shows "
            "symptoms, is first diagnosed, or is first treated during the "
            "first 60 days after the policy start date. This illness "
            "waiting period applies again to a new family member from the "
            "date that person is added to the policy. It does not apply "
            "to accidental injury, which is covered under Clause 3.1."
        ),
    ),
    Clause(
        product="family-health",
        version="2025",
        clause_id="3.2",
        page=5,
        text=(
            "We do not pay for treatment of an illness that first shows "
            "symptoms, is first diagnosed, or is first treated during the "
            "first 30 days after the policy start date. This illness "
            "waiting period applies again to a new family member from the "
            "date that person is added to the policy. It does not apply "
            "to accidental injury, which is covered under Clause 3.1."
        ),
    ),
]

QUESTION = "How long is the illness waiting period on my 2023 policy?"
# endregion


# region: demo
def demo() -> str:
    runs = [
        ("Without a product and version filter:", None, None,
         "Fluent, cited, and wrong: that is the 2025 clause."),
        ("With product and version filter (family-health, 2023):",
         "family-health", "2023",
         "Same similarity, right version, right number."),
        ("With a mistyped version (family-health, 2032):",
         "family-health", "2032",
         "An empty pool refuses. It does not crash or guess."),
    ]
    lines = [f"Question: {QUESTION}", ""]
    for heading, product, version, note in runs:
        lines.append(heading)
        ranked = retrieve(CLAUSES, QUESTION, product=product, version=version)
        for score, clause in ranked:
            lines.append(f"  score {score}  {clause.citation}")
        lines.append(f"  Answer: {answer_top(ranked)}")
        lines.append(f"  -> {note}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"
# endregion


if __name__ == "__main__":
    output = demo()
    print(output, end="")
    if "--record" in sys.argv:
        path = Path(__file__).parent.parent / "recordings" / "ch01-wrong-version.txt"
        path.write_text(output, encoding="utf-8")
        print(f"[recorded to {path.name}]")
