"""Tests for Chapter 3 code and exercise solutions.
Book: Chapter 3, section 3.9
Run: python3 tests/test_ch03.py
"""

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent


def run(script: str, offline: bool = False) -> str:
    environment = dict(os.environ)
    if offline:
        environment["OFFLINE"] = "1"
    result = subprocess.run(
        [sys.executable, script], cwd=ROOT, capture_output=True, text=True,
        check=True, env=environment,
    )
    return result.stdout


run("ch03/make_wording_pdfs.py")
load = run("ch03/load_clauses.py")
assert "Clause records: 22" in load
assert "header 13, footer 13, contents entries 22" in load
assert "Annual limit | USD 300,000" in load
assert "Header or footer text left in clause bodies: 0" in load
check = run("ch03/check_parse.py")
assert "All checks passed: 110 clauses, 5 tables, 10 footnotes" in check
assert load == (ROOT / "recordings" / "ch03-load.txt").read_text("utf-8")
assert check == (ROOT / "recordings" / "ch03-check.txt").read_text("utf-8")
assert run("ch03/load_clauses.py", offline=True) == load
assert run("ch03/check_parse.py", offline=True) == check
offline = run("ch03/offline.py")
assert offline == load + check
assert "USD 500,000" in run("solutions/ch03/ex1_load_2026.py")
assert "5 of 22 clause bodies mention USD" in run(
    "solutions/ch03/ex2_amount_clauses.py")
waiting = run("solutions/ch03/ex3_waiting_periods.py")
assert "2022 parsed 90 days" in waiting and waiting.count("match True") == 5
print("ch03 tests passed")
