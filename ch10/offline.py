"""Replay the recorded Chapter 10 runs, downloading nothing.
Book: Chapter 10, section 10.2
Run: python3 ch10/offline.py
"""
from pathlib import Path

RECORDINGS = Path(__file__).parent.parent / "recordings"

if __name__ == "__main__":
    for name in ("ch10-record-answers.txt", "ch10-check-citations.txt",
                 "ch10-score-answers.txt", "ch10-judge-answers.txt"):
        print((RECORDINGS / name).read_text(encoding="utf-8"), end="")
