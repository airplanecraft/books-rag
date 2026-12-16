"""Exercise 2: list every product that has a Clause 4.1.
Book: Chapter 2, section 2.8
Run: python3 solutions/ch02/ex2_clause_collisions.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2] / "ch02"))
from corpus_manifest import load_corpus

for clause in load_corpus()["clauses"]:
    if clause["clause_id"] == "4.1":
        print(clause["product"], clause["version"], clause["heading"])
