"""Exercise 2: list 2024 clauses whose body mentions a USD amount.
Book: Chapter 3, section 3.9
Run: python3 solutions/ch03/ex2_amount_clauses.py
"""

import sys
from pathlib import Path

ROOT = Path(__file__).parents[2]
sys.path.insert(0, str(ROOT / "ch03"))
from load_clauses import attach_tables, load_wording

path = ROOT / "workspace" / "family-health-2024.pdf"
loaded = load_wording(path, "2024")
attach_tables(path, loaded)
found = [record for record in loaded["records"] if "USD" in record["body"]]
for record in found:
    print(f"Clause {record['clause_id']} p.{record['page']}: {record['heading']}")
print(f"{len(found)} of {len(loaded['records'])} clause bodies mention USD")
