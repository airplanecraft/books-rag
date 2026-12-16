"""Replay the recorded Chapter 13 runs, downloading nothing.
Book: Chapter 13, section 13.2
Run: python3 ch13/offline.py
"""
from pathlib import Path

RECORDINGS = Path(__file__).parent.parent / "recordings"

if __name__ == "__main__":
    for name in ("ch13-update-index.txt", "ch13-regression-check.txt"):
        print((RECORDINGS / name).read_text(encoding="utf-8"), end="")
