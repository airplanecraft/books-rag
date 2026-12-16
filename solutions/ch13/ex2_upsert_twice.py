"""Exercise 2: upsert the same clause twice; count what changes.
Book: Chapter 13, section 13.3
Run: python3 solutions/ch13/ex2_upsert_twice.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).parents[2]
sys.path.insert(0, str(ROOT / "ch13"))
from audit import manifest
from corpus import load_corpus, load_vectors, new_chunks
from drills import build_pair
from store import apply_update, read_points

corpus, vectors = load_corpus(), load_vectors()
folder = ROOT / "workspace" / "qdrant-ch13-ex2"
_, points = build_pair(folder, corpus, vectors)
before = manifest("idx-2026", "idx-2025", points, "exercise")
clause = [chunk for chunk in new_chunks(corpus)
          if chunk["metadata"].get("clause_id") == "4.1"]
for run in (1, 2):
    apply_update(folder / "idx-2026", clause, [], vectors)
    points = read_points(folder / "idx-2026")
    after = manifest("idx-2026", "idx-2025", points, "exercise")
    print(f"After correction upsert {run}: {after['points']} points, "
          f"hash {after['hash']}")
print(f"Hash before: {before['hash']}. Deterministic ids make the "
      "correction land on the same point, so nothing duplicates.")
