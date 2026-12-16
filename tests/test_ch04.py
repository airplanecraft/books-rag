"""Tests for Chapter 4 code and exercise solutions.
Book: Chapter 4, section 4.5
Run: python3 tests/test_ch04.py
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


chunks = run("ch04/chunk_by_clause.py")
assert "Clause chunks: 128" in chunks
assert "Supporting-document chunks: 4" in chunks
assert "parent_clause=family-health/2024/5.4" in chunks
assert "part 2 of 3: 208 characters" in chunks
compare = run("ch04/compare_chunking.py")
assert "clause chunks                     128  128/128" in compare
assert "fixed 500, overlap 0              104   32/128" in compare
assert "fixed 500, overlap 100            125   12/128" in compare
assert "recursive 1000, overlap 100        64  128/128     61" in compare
assert "107 chunks, 5 holding text from two versions" in compare
assert "24 percent duplicated" in compare
for script, recording in (("ch04/chunk_by_clause.py", "ch04-clause-chunks.txt"),
                          ("ch04/compare_chunking.py", "ch04-compare.txt")):
    recorded = (ROOT / "recordings" / recording).read_text(encoding="utf-8")
    assert run(script) == recorded
    assert run(script, offline=True) == recorded
assert "0/128 clauses intact" in run("solutions/ch04/ex1_smaller_windows.py")
assert "whole clause fetched" in run("solutions/ch04/ex2_fetch_parent.py")
ex3 = run("solutions/ch04/ex3_dental_by_version.py")
assert "unique chunk keys: 128 of 128" in ex3
assert "2026 Clause 5.4: USD 1,500" in ex3
offline = run("ch04/offline.py")
recorded = "".join((ROOT / "recordings" / name).read_text(encoding="utf-8")
                   for name in ("ch04-clause-chunks.txt", "ch04-compare.txt"))
assert offline == recorded
print("ch04 tests passed")
