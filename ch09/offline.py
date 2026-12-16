"""Replay the recorded Chapter 9 run, downloading nothing.
Book: Chapter 9, section 9.1
Run: python3 ch09/offline.py
"""
from pathlib import Path

RECORDINGS = Path(__file__).parent.parent / "recordings"

if __name__ == "__main__":
    print((RECORDINGS / "ch09-score-retrieval.txt")
          .read_text(encoding="utf-8"), end="")
