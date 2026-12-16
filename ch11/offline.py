"""Replay the recorded Chapter 11 runs, downloading nothing.
Book: Chapter 11, section 11.1
Run: python3 ch11/offline.py
"""
from pathlib import Path

RECORDINGS = Path(__file__).parent.parent / "recordings"

if __name__ == "__main__":
    for name in ("ch11-hybrid-search.txt", "ch11-rerank.txt"):
        print((RECORDINGS / name).read_text(encoding="utf-8"),
              end="")
