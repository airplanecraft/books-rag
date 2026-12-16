"""Exercise 2: add the 2022 version of Clause 3.2, at 90 days.
Book: Chapter 1, section 1.5
Run: python solutions/ch01/ex2_three_versions.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "ch01"))

from common import Clause, answer_top, retrieve  # noqa: E402
from wrong_version import CLAUSES, QUESTION  # noqa: E402

CLAUSE_2022 = Clause(
    product="family-health",
    version="2022",
    clause_id="3.2",
    page=5,
    text=(
        "We do not pay for treatment of an illness that first shows "
        "symptoms, is first diagnosed, or is first treated during the "
        "first 90 days after the policy start date. This illness "
        "waiting period applies again to a new family member from the "
        "date that person is added to the policy. It does not apply "
        "to accidental injury, which is covered under Clause 3.1."
    ),
)

THREE_VERSIONS = [*CLAUSES, CLAUSE_2022]

if __name__ == "__main__":
    print(f"Question: {QUESTION}")
    print()
    print("Without a version filter:")
    ranked = retrieve(THREE_VERSIONS, QUESTION)
    for score, clause in ranked:
        print(f"  score {score}  {clause.citation}")
    print(f"  Answer: {answer_top(ranked)}")
    print()
    print("With product and version filter (family-health, 2022):")
    ranked = retrieve(THREE_VERSIONS, QUESTION, product="family-health", version="2022")
    for score, clause in ranked:
        print(f"  score {score}  {clause.citation}")
    print(f"  Answer: {answer_top(ranked)}")
    print()
    print(
        "Why: all three clauses score the same. The demo breaks ties "
        "toward the newest version on purpose, so 2025 is first until "
        "the filter removes it. Real tie order is arbitrary."
    )
