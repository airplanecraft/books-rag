"""Exercise 1: a deductible from another version, caught by the check.
Book: Chapter 8, section 8.4
Run: python3 solutions/ch08/ex1_wrong_deductible.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2] / "ch08"))
from verify_citations import answer, cite, demo_pack, verify_answer

# The 2022 and 2023 deductible was USD 1,000. Cited to the 2024
# clause 4.3, whose text says USD 500, the check must catch it.
structured = answer(
    "Under the 2024 version, you pay the first USD 1,000 of eligible "
    "expenses each policy year.", [cite("4.3", 7)])
failures = verify_answer(structured, demo_pack(), "2024")
print("FAIL" if failures else "PASS")
for failure in failures:
    print(f"caught: {failure}")
