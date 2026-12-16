"""Tests for Chapter 7 code and exercise solutions.
Book: Chapter 7, section 7.6
Run: python3 tests/test_ch07.py
"""

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT / "ch07"))


def run(script: str, offline: bool = False) -> str:
    env = {**os.environ, "OFFLINE": "1"} if offline else None
    result = subprocess.run(
        [sys.executable, script], cwd=ROOT, capture_output=True,
        text=True, check=True, env=env)
    return result.stdout


# Offline replay needs no model and no Qdrant, byte for byte.
recorded = "".join((ROOT / "recordings" / name).read_text(encoding="utf-8")
                   for name in ("ch07-parse-question.txt",
                                "ch07-version-retriever.txt"))
assert run("ch07/offline.py") == recorded
for script, name in (("ch07/parse_question.py", "ch07-parse-question.txt"),
                     ("ch07/version_retriever.py",
                      "ch07-version-retriever.txt")):
    assert run(script, offline=True) == (ROOT / "recordings" / name).read_text(
        encoding="utf-8")

# The rules reader and the decision step, without any model.
from parse_question import CASES, decide, parse_rules, score  # noqa: E402

for name, question, expected in CASES:
    fields_ok, decision_ok = score(parse_rules(question), expected)
    assert (fields_ok, decision_ok) == (5, True), name
conflict = parse_rules(
    "My 2025 Family Health policy started on 2023-03-01. "
    "What is my annual limit?")
assert decide(conflict).startswith("ask: version 2025 disagrees")
unknown = parse_rules("My 2032 Family Health policy: waiting period?")
assert decide(unknown).startswith("ask: no family-health version 2032")
assert decide(parse_rules("How long is the waiting period?")).startswith("ask:")

ex2 = run("solutions/ch07/ex2_conflicting_version.py")
assert ex2.count("decision: ask:") == 3

try:
    import langchain_qdrant  # noqa: F401
    import qdrant_client  # noqa: F401
except ImportError:
    print("ch07 tests passed (offline and rules only; Qdrant not installed)")
    sys.exit(0)

retriever = run("ch07/version_retriever.py")
assert retriever == (ROOT / "recordings" /
                     "ch07-version-retriever.txt").read_text(encoding="utf-8")
assert "no filter, top-5" in retriever and "46" in retriever
assert "MMR, no filter, k=5" in retriever

ex1 = run("solutions/ch07/ex1_threshold_055.py")
assert "keep score >= 0.55: expected found 12 of 12" in ex1
assert "wrong hits 0, returned 33, empty 0" in ex1
ex3 = run("solutions/ch07/ex3_parse_then_retrieve.py")
assert "parsed decision matches expected version: 12 of 12" in ex3
assert "expected clause in top-5: 12 of 12; wrong-version hits: 0" in ex3
print("ch07 tests passed")
