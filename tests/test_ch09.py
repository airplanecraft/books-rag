"""Tests for Chapter 9 code and exercise solutions.
Book: Chapter 9, section 9.6
Run: python3 tests/test_ch09.py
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


# Offline replay needs no model and must match the recording exactly.
recorded = (ROOT / "recordings" / "ch09-score-retrieval.txt").read_text(
    encoding="utf-8")
assert run("ch09/offline.py") == recorded
assert run("ch09/score_retrieval.py", offline=True) == recorded

# The scoring run itself needs no model either: vectors are cached.
# It must reproduce the recording byte for byte.
assert run("ch09/score_retrieval.py") == recorded
assert "recall@5 (strict)" in recorded
assert "47/50 (94%)" in recorded and "37/50 (74%)" in recorded
assert "207/207 (100%)" in recorded and "44/238 (18%)" in recorded
assert "G047 not recalled, missing clause 1.2" in recorded

# The frozen gold set: 72 questions, version gold-v1.
gold = (ROOT / "eval" / "gold-questions.yaml").read_text(encoding="utf-8")
assert "version: gold-v1" in gold
assert gold.count("- id: G") == 72

ex1 = run("solutions/ch09/ex1_recall_at_3.py")
assert "recall@3: no filter 22/50, version filter 46/50" in ex1
assert "recall@1: no filter 8/50, version filter 37/50" in ex1
ex2 = run("solutions/ch09/ex2_by_version.py")
assert "version 2024: recall@5 14/15" in ex2
assert "version 2022: recall@5 8/8" in ex2
ex3 = run("solutions/ch09/ex3_failure_drilldown.py")
assert "G047 clause 1.2: pool rank 15 of 24" in ex3
assert "G068 clause 9.2: pool rank 19 of 24" in ex3
print("ch09 tests passed")
