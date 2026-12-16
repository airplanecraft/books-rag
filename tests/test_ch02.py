"""Tests for Chapter 2 code and exercise solutions.
Book: Chapter 2, section 2.8
Run: python3 tests/test_ch02.py
"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent


def run(script: str) -> str:
    result = subprocess.run(
        [sys.executable, script], cwd=ROOT, capture_output=True, text=True, check=True
    )
    return result.stdout


manifest = run("ch02/corpus_manifest.py")
assert "Clauses: 128 total" in manifest
assert "Unique keys product+version+clause_id: 128 of 128" in manifest
metadata = run("ch02/metadata_schema.py")
assert "before renewal: 2023" in metadata
assert "after renewal: 2024" in metadata
assert "clarify: missing purchase or renewal date" in metadata
assert "Validated 128 clauses and 4 supporting documents" in metadata
assert "clarify: treatment date is before the purchase date" in metadata
assert "enters the 2024 pool: True" in metadata
ex1 = run("solutions/ch02/ex1_2026_version.py")
assert ex1.splitlines()[0] == "2024"
assert "clarify: after this policy year" in ex1
assert "home-guard 2025 Dwelling limit" in run("solutions/ch02/ex2_clause_collisions.py")
assert "2026 500000 FAQ is stale" in run("solutions/ch02/ex3_faq_check.py")
offline = run("ch02/offline.py")
recorded = "".join(
    (ROOT / "recordings" / name).read_text(encoding="utf-8")
    for name in ("ch02-manifest.txt", "ch02-metadata.txt")
)
assert offline == recorded
print("ch02 tests passed")
