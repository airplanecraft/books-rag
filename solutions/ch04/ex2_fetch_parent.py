"""Exercise 2: fetch the whole parent clause from one child chunk.
Book: Chapter 4, section 4.2
Run: python3 solutions/ch04/ex2_fetch_parent.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2] / "ch04"))
from chunk_by_clause import clause_chunks, load_corpus, split_long_clause

chunks = clause_chunks(load_corpus())
by_parent = {f"{c['metadata']['product']}/{c['metadata']['version']}/"
             f"{c['metadata']['clause_id']}": c for c in chunks}
example = by_parent["family-health/2024/5.4"]
children = split_long_clause(example, max_characters=240)
child = children[1]
parent = by_parent[child["metadata"]["parent_clause"]]
print(f"child part {child['metadata']['part']} of "
      f"{child['metadata']['parts']}: {len(child['text'])} characters")
print(f"parent {child['metadata']['parent_clause']}: "
      f"{len(parent['text'])} characters, whole clause fetched")
print(parent["text"].split("\n")[0])
