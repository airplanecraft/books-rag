"""Exercise 3: the gate arithmetic on a copied baseline.
Book: Chapter 15, section 15.7
Run: python3 solutions/ch15/ex3_new_corpus_gate.py
"""
import json, sys
from pathlib import Path

ROOT = Path(__file__).parents[2]
baseline = json.loads((ROOT / "ch15" / "baseline.json")
                      .read_text(encoding="utf-8"))["gated"]
# A pretend migration result: every measure holds except citation
# support, which slips. The gate must fail on that one line.
pretend = dict(baseline, citation_support=0.900)
for key, base in baseline.items():
    verdict = "PASS" if pretend[key] >= base else "FAIL"
    print(f"{verdict}  {key}: {pretend[key]:.3f} against {base:.3f}")
print("Gate: FAIL. Undo the change, or record the trade-off.")
