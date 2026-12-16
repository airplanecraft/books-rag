"""Exercise 3: both versions, then two faults that must refuse.
Book: Chapter 1, section 1.5
Run: python solutions/ch01/ex3_both_versions.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "ch01"))

from common import answer_top, retrieve  # noqa: E402
from wrong_version import CLAUSES  # noqa: E402

if __name__ == "__main__":
    runs = [
        ("family-health", "2023"),
        ("family-health", "2025"),
        # Faults, predicted before running: a mistyped version and a
        # product the demo never loaded. Both pools are empty, so both
        # runs refuse instead of crashing or guessing a number.
        ("family-health", "2032"),
        ("trip-safe", "2023"),
    ]
    for product, version in runs:
        question = (
            f"How long is the illness waiting period on my {version} policy?"
        )
        ranked = retrieve(CLAUSES, question, product=product, version=version)
        print(f"Question: {question} (product={product})")
        print(f"Answer: {answer_top(ranked)}")
        print()
