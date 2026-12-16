"""Exercise 1: fixed windows of 300 characters, overlap 50.
Book: Chapter 4, section 4.3
Run: python3 solutions/ch04/ex1_smaller_windows.py
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2] / "ch04"))
from chunk_by_clause import documents, load_corpus
from compare_chunking import fixed_length, measure

docs = documents(load_corpus())
row = measure(docs, lambda text, spans: fixed_length(text, 300, 50))
print(f"fixed 300, overlap 50: {row['chunks']} chunks, "
      f"{row['intact']}/128 clauses intact, {row['mixed']} mixed, "
      f"{row['split']} number sentences split")
