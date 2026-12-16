"""Replay the recorded Chapter 15 runs, downloading nothing.
Book: Chapter 15, section 15.2
Run: python3 ch15/offline.py
"""
from pathlib import Path

RECORDINGS = Path(__file__).parent.parent / "recordings"

if __name__ == "__main__":
    for name in ("ch15-claims-desk.txt", "ch15-acceptance.txt"):
        print((RECORDINGS / name).read_text(encoding="utf-8"), end="")
