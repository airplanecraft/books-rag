"""Exercise 1: ask about a 2025 policy, predict first, then run.
Book: Chapter 1, section 1.5
Run: python solutions/ch01/ex1_2025_question.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "ch01"))

from common import answer_top, retrieve  # noqa: E402
from wrong_version import CLAUSES  # noqa: E402

QUESTION = "How long is the illness waiting period on my 2025 policy?"

# Prediction, written before running: both clauses still score the same,
# so the tie break puts the newest version first. Without a filter the
# answer is 30 days from the 2025 clause, correct this time by luck.
# The family-health 2023 call still answers 60 days, now wrong for the
# question, because the filter is only as good as the version passed in.

if __name__ == "__main__":
    print(f"Question: {QUESTION}")
    print()
    print("Without a version filter:")
    ranked = retrieve(CLAUSES, QUESTION)
    for score, clause in ranked:
        print(f"  score {score}  {clause.citation}")
    print(f"  Answer: {answer_top(ranked)}")
    print()
    print("With product and version filter (family-health, 2023):")
    ranked = retrieve(CLAUSES, QUESTION, product="family-health", version="2023")
    for score, clause in ranked:
        print(f"  score {score}  {clause.citation}")
    print(f"  Answer: {answer_top(ranked)}")
