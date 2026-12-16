"""Exercise 2: count drafted answers that cite nothing at all.
Book: Chapter 10, section 10.3
Run: python3 solutions/ch10/ex2_uncited_drafts.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2] / "ch10"))
from scoring import drafted, load_all

questions, records, pages = load_all()
drafts = drafted(records)
uncited = [r["id"] for r in drafts if not r["draft"].get("citations")]
print(f"Drafted answers: {len(drafts)}")
print(f"Drafts citing nothing: {len(uncited)}"
      + (f" ({', '.join(uncited)})" if uncited else ""))
print("An uncited draft can never be supported, whatever it claims.")
