"""Tests for Chapter 11 code and exercise solutions.
Book: Chapter 11, section 11.7
Run: python3 tests/test_ch11.py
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


# Offline replay needs no model and must match the recordings.
hybrid = (ROOT / "recordings" / "ch11-hybrid-search.txt").read_text(
    encoding="utf-8")
rerank = (ROOT / "recordings" / "ch11-rerank.txt").read_text(
    encoding="utf-8")
assert run("ch11/offline.py") == hybrid + rerank
assert run("ch11/hybrid_search.py", offline=True) == hybrid
assert run("ch11/rerank.py", offline=True) == rerank

# Both live runs reproduce the recordings byte for byte: vectors
# and rerank scores are cached, so neither loads a model.
assert run("ch11/hybrid_search.py") == hybrid
assert run("ch11/rerank.py") == rerank
assert "47/50 (94%)" in hybrid and "46/50 (92%)" in hybrid
assert "G032 missing clause 5.4 (rank 7 in top-10)" in hybrid
assert "Version machine check" in rerank

ex1 = run("solutions/ch11/ex1_dense_weight.py")
assert "dense weight 2: recall@5 47/50, MRR 0.863" in ex1
ex2 = run("solutions/ch11/ex2_keyword_categories.py")
assert "numeric_date_exact" in ex2 and "10/10 (100%)" in ex2
ex3 = run("solutions/ch11/ex3_candidate_width.py")
assert "width 10: recall@5 46/50, MRR 0.890" in ex3
assert "width 5: recall@5 46/50, MRR 0.872" in ex3
print("ch11 tests passed")
