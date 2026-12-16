"""Replay the recorded Chapter 5 runs, downloading nothing.
Book: Chapter 5, section 5.1
Run: python3 ch05/offline.py
"""

from pathlib import Path

RECORDINGS = Path(__file__).parent.parent / "recordings"

if __name__ == "__main__":
    for name in ("ch05-embed-clauses.txt", "ch05-nearest-neighbours.txt"):
        print((RECORDINGS / name).read_text(encoding="utf-8"), end="")
