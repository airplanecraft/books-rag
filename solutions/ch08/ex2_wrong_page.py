"""Exercise 2: the right clause on the wrong page is still caught.
Book: Chapter 8, section 8.4
Run: python3 solutions/ch08/ex2_wrong_page.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2] / "ch08"))
from verify_citations import answer, cite, demo_pack, verify_answer

# Same good conclusion, but the citation says page 9. Clause 3.2 of
# the 2024 wording sits on page 5, so the citation lands nowhere.
structured = answer(
    "Under the 2024 version, the illness waiting period is 60 days.",
    [cite("3.2", 9)])
failures = verify_answer(structured, demo_pack(), "2024")
print("FAIL" if failures else "PASS")
for failure in failures:
    print(f"caught: {failure}")
