"""Exercise 3: gate the good candidate and the bad one, side by side.
Book: Chapter 13, section 13.4
Run: python3 solutions/ch13/ex3_gate_both.py
"""
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).parents[2]
sys.path.insert(0, str(ROOT / "ch13"))
from corpus import load_corpus, load_vectors
from drills import bad_candidate, build_pair
from pack import probe, question_vectors
from scoring import gate, score, show

corpus, vectors = load_corpus(), load_vectors()
questions = question_vectors()
gold = yaml.safe_load((ROOT / "eval" / "gold-questions.yaml")
                      .read_text(encoding="utf-8"))["questions"]
MAIN = ("single_version_fact", "numeric_date_exact", "exclusion",
        "multi_hop", "induced_wrong_version")
main = [q for q in gold if q["category"] in MAIN]
old = [q for q in main if q["expected_versions"][0] < "2026"]
folder = ROOT / "workspace" / "qdrant-ch13-ex3"
points_before, points_after = build_pair(folder, corpus, vectors)
points_bad = bad_candidate(folder, corpus, vectors)
old_before = score(old, points_before, questions)
for name, points in (("idx-2026", points_after),
                     ("idx-2026-bad", points_bad)):
    pack, _, _ = probe(points, questions, "G020", "2026")
    probes_ok = bool(pack and pack[0]["version"] == "2026")
    failures = gate(points, 132, old_before,
                    score(old, points, questions), probes_ok)
    print(show(name, score(old, points, questions)))
    print(f"  gate: {'PASS' if not failures else 'FAIL'}"
          + ("" if not failures else f" ({'; '.join(failures)})"))
print("Same counts, same old recall: only the key, entry, and probe "
      "checks separate the two candidates.")
