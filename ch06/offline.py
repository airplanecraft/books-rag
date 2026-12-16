"""Replay the recorded Chapter 6 runs, downloading nothing.
Book: Chapter 6, section 6.2
Run: python3 ch06/offline.py
"""

from pathlib import Path

RECORDINGS = Path(__file__).parent.parent / "recordings"

if __name__ == "__main__":
    for name in ("ch06-build-index.txt", "ch06-filtered-search.txt"):
        print((RECORDINGS / name).read_text(encoding="utf-8"), end="")
