"""Replay the recorded Chapter 2 runs, downloading nothing.
Book: Chapter 2, section 2.2
Run: python3 ch02/offline.py
"""

from pathlib import Path

RECORDINGS = Path(__file__).parent.parent / "recordings"

if __name__ == "__main__":
    for name in ("ch02-manifest.txt", "ch02-metadata.txt"):
        print((RECORDINGS / name).read_text(encoding="utf-8"), end="")
