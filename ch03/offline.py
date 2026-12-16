"""Replay the recorded Chapter 3 runs, downloading nothing.
Book: Chapter 3, section 3.2
Run: python3 ch03/offline.py
"""

from pathlib import Path

RECORDINGS = Path(__file__).parent.parent / "recordings"

if __name__ == "__main__":
    for name in ("ch03-load.txt", "ch03-check.txt"):
        print((RECORDINGS / name).read_text(encoding="utf-8"), end="")
