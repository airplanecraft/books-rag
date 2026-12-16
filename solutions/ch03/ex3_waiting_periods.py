"""Exercise 3: parsed waiting period per version against the source data.
Book: Chapter 3, section 3.9
Run: python3 solutions/ch03/ex3_waiting_periods.py
"""

import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).parents[2]
sys.path.insert(0, str(ROOT / "ch03"))
from load_clauses import attach_tables, load_wording

corpus = yaml.safe_load((ROOT / "corpus" / "clauses.yaml").read_text("utf-8"))
for version in ["2022", "2023", "2024", "2025", "2026"]:
    path = ROOT / "workspace" / f"family-health-{version}.pdf"
    loaded = load_wording(path, version)
    attach_tables(path, loaded)
    body = {r["clause_id"]: r for r in loaded["records"]}["3.2"]["body"]
    parsed = int(re.search(r"first (\d+) days", body).group(1))
    source = [c for c in corpus["clauses"] if c["product"] == "family-health"
              and c["version"] == version and c["clause_id"] == "3.2"][0]
    expected = source["key_facts"]["illness_waiting_days"]
    print(f"{version} parsed {parsed} days, source {expected} days, "
          f"match {parsed == expected}")
