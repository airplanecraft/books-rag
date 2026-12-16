"""Replay the recorded Chapter 7 runs, downloading nothing.
Book: Chapter 7, section 7.1
Run: python3 ch07/offline.py
"""

from pathlib import Path

RECORDINGS = Path(__file__).parent.parent / "recordings"

if __name__ == "__main__":
    for name in ("ch07-parse-question.txt", "ch07-version-retriever.txt"):
        print((RECORDINGS / name).read_text(encoding="utf-8"), end="")
