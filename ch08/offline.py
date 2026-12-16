"""Replay the recorded Chapter 8 runs, downloading nothing.
Book: Chapter 8, section 8.3
Run: python3 ch08/offline.py
"""
from pathlib import Path

RECORDINGS = Path(__file__).parent.parent / "recordings"

if __name__ == "__main__":
    for name in ("ch08-answer-graph.txt", "ch08-verify-citations.txt"):
        print((RECORDINGS / name).read_text(encoding="utf-8"), end="")
