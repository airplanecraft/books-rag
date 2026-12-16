"""Exercise 1: raise one baseline measure; watch the gate fail.
Book: Chapter 10, section 10.5
Run: python3 solutions/ch10/ex1_raise_baseline.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2] / "ch10"))
from score_answers import gate
from scoring import load_all, measures

questions, records, pages = load_all()
current = measures(questions, records, pages)
baseline = json.loads((Path(__file__).parents[2] / "ch10"
                       / "baseline.json").read_text("utf-8"))["gated"]

# The recorded answers did not change. Only the bar moved, so the
# gate must fail on exactly the measure that was raised.
raised = dict(baseline)
raised["version_declaration"] = min(1.0, baseline["version_declaration"] + 0.1)
for line in gate(current, raised):
    print(line)
