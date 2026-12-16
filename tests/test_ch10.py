"""Tests for Chapter 10 code and exercise solutions.
Book: Chapter 10, section 10.8
Run: python3 tests/test_ch10.py
"""

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
NAMES = ("ch10-record-answers.txt", "ch10-check-citations.txt",
         "ch10-score-answers.txt", "ch10-judge-answers.txt")


def run(script: str, offline: bool = False) -> str:
    env = {**os.environ, "OFFLINE": "1"} if offline else None
    result = subprocess.run(
        [sys.executable, script], cwd=ROOT, capture_output=True,
        text=True, check=True, env=env)
    return result.stdout


# Offline replay needs no model and must match the recordings byte for byte.
recorded = "".join((ROOT / "recordings" / name).read_text(encoding="utf-8")
                   for name in NAMES)
assert run("ch10/offline.py") == recorded
for script, name in (("ch10/record_answers.py", NAMES[0]),
                     ("ch10/check_citations.py", NAMES[1]),
                     ("ch10/score_answers.py", NAMES[2]),
                     ("ch10/judge_answers.py", NAMES[3])):
    assert run(script, offline=True) == (ROOT / "recordings" / name).read_text(
        encoding="utf-8"), script

# Scoring is deterministic and needs no model: re-scoring the saved
# answers reproduces the recorded scorecard and verdicts exactly.
assert run("ch10/check_citations.py") == (ROOT / "recordings" / NAMES[1]).read_text(
    encoding="utf-8")
assert run("ch10/score_answers.py") == (ROOT / "recordings" / NAMES[2]).read_text(
    encoding="utf-8")

# The recorded answer set is complete: 36 stage-one records plus the
# six stage-two refusal records, each with a route.
answers = json.loads((ROOT / "ch10" / "answers.json").read_text("utf-8"))
records = answers["records"]
assert len(records) == 42, len(records)
assert sum(r["stage"] == 1 for r in records) == 36
assert sum(r["stage"] == 2 for r in records) == 6
assert all(r["route"] in ("answered", "asked", "refused") for r in records)

# The gate passes against the saved baseline and fails the drill.
sys.path.insert(0, str(ROOT / "ch10"))
from score_answers import gate  # noqa: E402
from scoring import load_all, measures  # noqa: E402

questions, saved_records, pages = load_all()
current = measures(questions, saved_records, pages)
baseline = json.loads((ROOT / "ch10" / "baseline.json").read_text("utf-8"))["gated"]
assert gate(current, baseline)[-1].startswith("Gate: PASS")
raised = dict(baseline)
raised["citation_support"] = min(1.0, baseline["citation_support"] + 0.1)
assert gate(current, raised)[-1].startswith("Gate: FAIL")

ex1 = run("solutions/ch10/ex1_raise_baseline.py")
assert "FAIL  version declaration" in ex1 and "Gate: FAIL" in ex1
ex2 = run("solutions/ch10/ex2_uncited_drafts.py")
assert "Drafts citing nothing:" in ex2
ex3 = run("solutions/ch10/ex3_one_category.py")
assert "Exclusion drafts:" in ex3
print("ch10 tests passed")
