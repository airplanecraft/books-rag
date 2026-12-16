"""Exercise 3: score one category on its own, exclusion questions.
Book: Chapter 10, section 10.4
Run: python3 solutions/ch10/ex3_one_category.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2] / "ch10"))
from scoring import citation_verdict, drafted, load_all

questions, records, pages = load_all()
rows = [r for r in drafted(records) if r["category"] == "exclusion"]
verdicts = [citation_verdict(citation, questions[r["id"]], r, pages)
            for r in rows for citation in r["draft"].get("citations") or []]
print(f"Exclusion drafts: {len(rows)}; citations: {len(verdicts)}; "
      f"supported: {verdicts.count('supported')}")
for record in rows:
    print(f"  {record['id']} route {record['route']}")
print("One category at a time shows where a blended score hides a weak spot.")
