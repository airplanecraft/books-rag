"""Replay the recorded Chapter 14 runs, downloading nothing.
Book: Chapter 14, section 14.1
Run: python3 ch14/offline.py
"""
from pathlib import Path

RECORDINGS = Path(__file__).parent.parent / "recordings"

if __name__ == "__main__":
    for name in ("ch14-permission-filter.txt",
                 "ch14-injection-guard.txt",
                 "ch14-human-review.txt"):
        print((RECORDINGS / name).read_text(encoding="utf-8"), end="")
