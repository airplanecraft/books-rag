"""Tests for Chapter 13 code and exercise solutions.
Book: Chapter 13, section 13.6
Run: python3 tests/test_ch13.py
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

# Offline replay needs no Qdrant and must match byte for byte.
recorded = "".join((ROOT / "recordings" / name).read_text(encoding="utf-8")
                   for name in ("ch13-update-index.txt",
                                "ch13-regression-check.txt"))
assert run("ch13/offline.py") == recorded
for script, name in (("ch13/update_index.py", "ch13-update-index.txt"),
                     ("ch13/regression_check.py",
                      "ch13-regression-check.txt")):
    assert run(script, offline=True) == (ROOT / "recordings" / name).read_text(
        encoding="utf-8"), script

sys.path.insert(0, str(ROOT / "ch13"))
from corpus import chunk_key, point_id  # noqa: E402
from pack import admitted, in_pool  # noqa: E402
from scoring import gate  # noqa: E402

metadata = {"product": "family-health", "version": "2024",
            "clause_id": "4.1", "status": "superseded"}
assert chunk_key(metadata) == "family-health/2024/4.1"
assert point_id(metadata) == point_id(dict(metadata))
assert in_pool(metadata, "family-health", "2024")  # status untested
rider = {"doc_id": "endorsement-2024-dental-rider",
         "authority": "endorsement", "requires_purchase": True}
assert admitted(rider, True) == ""
assert "not shown" in admitted(rider, False)
assert "not shown" in admitted(rider, None)
assert admitted({"doc_id": "faq", "authority": "faq"}, True)
base = {"recall5": 39, "total": 41, "mrr": 0.935,
        "version": (177, 177)}
assert gate([], 0, base, dict(base), True) == []
assert gate([], 1, base, dict(base), True)

try:
    import langchain_qdrant  # noqa: F401
    import qdrant_client  # noqa: F401
except ImportError:
    print("ch13 tests passed (offline only; Qdrant not installed)")
    sys.exit(0)

update = run("ch13/update_index.py")
assert update == (ROOT / "recordings" / "ch13-update-index.txt").read_text(
    encoding="utf-8")
assert "108 points" in update and "132 points" in update
regression = run("ch13/regression_check.py")
assert regression == (ROOT / "recordings"
                      / "ch13-regression-check.txt").read_text(
                          encoding="utf-8")
assert "old, idx-2026          recall@5 39/41" in regression
assert "new, idx-2026          recall@5 8/9" in regression
assert "Gate on idx-2026-bad: FAIL" in regression
ex1 = run("solutions/ch13/ex1_status_filter.py")
assert "with status=current added: 1 points" in ex1
ex2 = run("solutions/ch13/ex2_upsert_twice.py")
assert ex2.count("132 points") == 2
ex3 = run("solutions/ch13/ex3_gate_both.py")
assert "gate: PASS" in ex3 and "gate: FAIL" in ex3
print("ch13 tests passed")
