"""Tests for Chapter 6 code and exercise solutions.
Book: Chapter 6, section 6.6
Run: python3 tests/test_ch06.py
"""

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent


def run(script: str, offline: bool = False) -> str:
    env = {**os.environ, "OFFLINE": "1"} if offline else None
    result = subprocess.run(
        [sys.executable, script], cwd=ROOT, capture_output=True,
        text=True, check=True, env=env)
    return result.stdout


# Offline replay needs no Qdrant and must match the recordings byte for byte.
recorded = "".join((ROOT / "recordings" / name).read_text(encoding="utf-8")
                   for name in ("ch06-build-index.txt",
                                "ch06-filtered-search.txt"))
assert run("ch06/offline.py") == recorded
for script, name in (("ch06/build_index.py", "ch06-build-index.txt"),
                     ("ch06/filtered_search.py", "ch06-filtered-search.txt")):
    assert run(script, offline=True) == (ROOT / "recordings" / name).read_text(
        encoding="utf-8")

try:
    import langchain_qdrant  # noqa: F401
    import qdrant_client  # noqa: F401
except ImportError:
    print("ch06 tests passed (offline only; Qdrant not installed)")
    sys.exit(0)

build = run("ch06/build_index.py")
assert "Points stored: 132 (128 clauses + 4 supporting documents)" in build
assert "family-health 114, home-guard 6, trip-safe 12" in build
assert build == (ROOT / "recordings" / "ch06-build-index.txt").read_text(
    encoding="utf-8")

search = run("ch06/filtered_search.py")
assert search.count("wrong-version clause hits: 0 of 10") == 2
assert "returns 0 results" in search
assert "132 points, still there" in search
assert search == (ROOT / "recordings" / "ch06-filtered-search.txt").read_text(
    encoding="utf-8")

ex1 = run("solutions/ch06/ex1_filter_2025.py")
assert "wrong-version clause hits: 0 of 10" in ex1
assert "family-health 2025" in ex1
ex2 = run("solutions/ch06/ex2_chinese_question.py")
assert "wrong-version clause hits: 0 of 10" in ex2
ex3 = run("solutions/ch06/ex3_every_version.py")
for row in ("2022: wrong-version clause hits 0 of 10, Clause 3.2 waiting period 90 days",
            "2024: wrong-version clause hits 0 of 10, Clause 3.2 waiting period 60 days",
            "2026: wrong-version clause hits 0 of 10, Clause 3.2 waiting period 30 days"):
    assert row in ex3, row
print("ch06 tests passed")
