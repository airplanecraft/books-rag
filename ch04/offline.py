"""Replay the recorded Chapter 4 runs, downloading nothing.
Book: Chapter 4, section 4.2
Run: python3 ch04/offline.py
"""

from pathlib import Path

RECORDINGS = Path(__file__).parent.parent / "recordings"

if __name__ == "__main__":
    for name in ("ch04-clause-chunks.txt", "ch04-compare.txt"):
        print((RECORDINGS / name).read_text(encoding="utf-8"), end="")
