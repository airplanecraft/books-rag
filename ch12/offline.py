"""Replay the recorded Chapter 12 runs, downloading nothing.
Book: Chapter 12, section 12.4
Run: python3 ch12/offline.py
"""
from pathlib import Path

RECORDINGS = Path(__file__).parent.parent / "recordings"

if __name__ == "__main__":
    for name in ("ch12-compare-versions.txt", "ch12-rewrite-retry.txt",
                 "ch12-gold-run.txt", "ch12-score-harder.txt"):
        print((RECORDINGS / name).read_text(encoding="utf-8"), end="")
