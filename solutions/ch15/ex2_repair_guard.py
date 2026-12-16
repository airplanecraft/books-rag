"""Exercise 2: a declared different year is never repaired.
Book: Chapter 15, section 15.7
Run: python3 solutions/ch15/ex2_repair_guard.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2] / "ch15"))
from desk_check import repair_versions, verify_answer

pack = [{"product": "family-health", "version": "2024",
         "clause_id": "3.2", "page": 5,
         "text": "illness waiting period 60 days"}]
cite = [{"product": "family-health", "version": "2024",
         "clause_id": "3.2", "page": 5}]
for declared in (["60 days"], ["2025"], ["family-health 2024"]):
    draft = {"versions": list(declared),
             "answer": "Under 2024 the waiting period is 60 days.",
             "citations": cite, "refused": False}
    repairs = repair_versions(draft, pack, ["2024"])
    failures = verify_answer(draft, pack, ["2024"])
    print(f"declared {declared}: repairs {len(repairs)}, "
          f"failures {len(failures)}")
