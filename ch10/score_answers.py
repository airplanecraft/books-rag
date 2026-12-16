"""The answer-layer scorecard and the regression gate.
Book: Chapter 10, section 10.3
Run: python3 ch10/score_answers.py
"""
from __future__ import annotations
import os, sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
RECORDING = ROOT / "recordings" / "ch10-score-answers.txt"
if __name__ == "__main__" and os.environ.get("OFFLINE") == "1":
    print(RECORDING.read_text(encoding="utf-8"), end=""); sys.exit(0)

import json, math
sys.path.insert(0, str(Path(__file__).parent))
from scoring import load_all, measures

HERE = Path(__file__).parent
LABELS = {
    "citation_support": "citation support (per citation)",
    "answers_fully_supported": "answers fully supported",
    "number_precision": "number precision (claimed are expected)",
    "number_coverage": "number coverage (expected are claimed)",
    "version_declaration": "version declaration correct",
    "answered_when_answerable": "answered when answerable",
    "refusal_stage_two": "refused when unanswerable (stage two)",
    "clarification": "asked when version unknown",
}
GATED = ["citation_support", "number_precision", "version_declaration",
         "refusal_stage_two", "clarification"]


def fraction(pair: tuple) -> float:
    return pair[0] / pair[1] if pair[1] else 1.0


# region: gate
def gate(current: dict, baseline: dict) -> list[str]:
    """The regression gate. Any gated measure below its baseline
    fails the change: undo it, or write the trade-off down where
    the next reader will see it. Equal is a pass."""
    lines = []
    for name in GATED:
        now, before = fraction(current[name]), baseline[name]
        verdict = "PASS" if now >= before - 1e-9 else "FAIL"
        lines.append(f"  {verdict}  {LABELS[name]}: {now:.3f} "
                     f"against baseline {before:.3f}")
    failed = any(line.startswith("  FAIL") for line in lines)
    lines.append("Gate: " + ("FAIL. Undo the change, or record the "
                             "trade-off." if failed else
                             "PASS. No gated measure went backwards."))
    return lines
# endregion


def scorecard(current: dict) -> list[str]:
    lines = ["Answer-layer scorecard (36 gold questions, chapter 8 system):", ""]
    for name, label in LABELS.items():
        hit, total = current[name]
        lines.append(f"  {label:<44} {hit:>2} of {total:<2}  {fraction((hit, total)):.3f}")
    return lines


def demo() -> str:
    questions, records, pages = load_all()
    current = measures(questions, records, pages)
    # Truncate, never round up: a baseline above the run that set it
    # would fail its own gate on a rounding error.
    baseline = {name: math.floor(fraction(current[name]) * 1e6) / 1e6
                for name in GATED}
    (HERE / "baseline.json").write_text(json.dumps(
        {"subset": "36 gold questions, first N per category",
         "system": "chapter 8, unchanged", "gated": baseline},
        indent=1) + "\n", encoding="utf-8")
    lines = scorecard(current)
    lines += ["", "Regression gate against the saved baseline "
              "(ch10/baseline.json):"]
    lines += gate(current, baseline)
    raised = dict(baseline)
    raised["citation_support"] = min(1.0, baseline["citation_support"] + 0.1)
    lines += ["", "Drill only: the same gate with the citation baseline "
              "raised by 0.100,",
              "so you can see a failing line before a real change causes one:"]
    lines += gate(current, raised)
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    if "--gate" in sys.argv:
        questions, records, pages = load_all()
        saved = json.loads(Path(sys.argv[sys.argv.index("--gate") + 1])
                           .read_text("utf-8"))["gated"]
        lines = gate(measures(questions, records, pages), saved)
        print("\n".join(lines))
        sys.exit(1 if lines[-1].startswith("Gate: FAIL") else 0)
    output = demo(); print(output, end="")
    if "--record" in sys.argv:
        RECORDING.parent.mkdir(parents=True, exist_ok=True)
        RECORDING.write_text(output, encoding="utf-8")
        print(f"[recorded to {RECORDING.name}]")
