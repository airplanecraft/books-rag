"""Exercise 1: load the 2026 wording and print two records.
Book: Chapter 3, section 3.9
Run: python3 solutions/ch03/ex1_load_2026.py
"""

import sys
from pathlib import Path

ROOT = Path(__file__).parents[2]
sys.path.insert(0, str(ROOT / "ch03"))
from load_clauses import attach_tables, load_wording

path = ROOT / "workspace" / "family-health-2026.pdf"
loaded = load_wording(path, "2026")
attach_tables(path, loaded)
by_id = {record["clause_id"]: record for record in loaded["records"]}
dental = by_id["5.4"]
print(f"Clause 5.4 p.{dental['page']}: {dental['heading']}")
print(f"Clause 4.1 annual limit cell: {by_id['4.1']['table'][1][1]}")
