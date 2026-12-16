"""Offline replay for Chapter 1: print the recorded run, download nothing.
Book: Chapter 1, section 1.5
Run: python ch01/offline.py
"""

from pathlib import Path

RECORDING = Path(__file__).parent.parent / "recordings" / "ch01-wrong-version.txt"

if __name__ == "__main__":
    print(RECORDING.read_text(encoding="utf-8"), end="")
