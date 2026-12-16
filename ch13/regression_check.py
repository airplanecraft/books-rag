"""Gold regression for the update, the gate, and a rollback drill.
Book: Chapter 13, section 13.4
Run: python3 ch13/regression_check.py
"""
from __future__ import annotations
import json, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
ROOT = Path(__file__).parent.parent
RECORDING = ROOT / "recordings" / "ch13-regression-check.txt"
if __name__ == "__main__" and os.environ.get("OFFLINE") == "1":
    print(RECORDING.read_text(encoding="utf-8"), end=""); sys.exit(0)

import yaml
from audit import AuditLog, format_entry, read_pointer, write_pointer
from corpus import load_corpus, load_vectors
from drills import bad_candidate, build_pair
from pack import citation, probe, question_vectors
from scoring import gate, score, show

FOLDER = ROOT / "workspace" / "qdrant-ch13-regression"
MAIN = ("single_version_fact", "numeric_date_exact", "exclusion",
        "multi_hop", "induced_wrong_version")

def demo() -> str:
    corpus, vectors = load_corpus(), load_vectors()
    questions = question_vectors()
    gold = yaml.safe_load((ROOT / "eval" / "gold-questions.yaml")
                          .read_text(encoding="utf-8"))["questions"]
    main = [q for q in gold if q["category"] in MAIN]
    old = [q for q in main if q["expected_versions"][0] < "2026"]
    new = [q for q in main if q["expected_versions"][0] == "2026"]
    points_before, points_after = build_pair(FOLDER, corpus, vectors)
    log = AuditLog(FOLDER / "audit-log.jsonl")
    lines = ["Gold regression for the 2026 update (chapter 9 measures,",
             "chapter 7 dense retriever, labels never inputs)",
             f"Scored questions: {len(main)} "
             f"({len(old)} old-version, {len(new)} expect 2026)", ""]
    old_before = score(old, points_before, questions)
    old_after = score(old, points_after, questions)
    new_before = score(new, points_before, questions)
    new_after = score(new, points_after, questions)
    lines += [show("old, idx-2025", old_before),
              show("old, idx-2026", old_after),
              show("new, idx-2025", new_before),
              show("new, idx-2026", new_after),
              show("all 50, idx-2026", score(main, points_after,
                                             questions)), ""]
    pack_old, _, _ = probe(points_after, questions, "G007", "2024")
    pack_new, _, _ = probe(points_after, questions, "G020", "2026")
    probes_ok = (pack_old and pack_old[0]["clause_id"] == "4.1"
                 and pack_old[0]["version"] == "2024"
                 and pack_new and pack_new[0]["clause_id"] == "4.1"
                 and pack_new[0]["version"] == "2026")
    failures = gate(points_after, 132, old_before, old_after,
                    bool(probes_ok))
    verdict = "PASS" if not failures else "FAIL " + "; ".join(failures)
    log.record("gate_result", index="idx-2026", verdict=verdict,
               old_recall=f"{old_after['recall5']}/{old_after['total']}",
               new_recall=f"{new_after['recall5']}/{new_after['total']}")
    lines.append(f"Gate on idx-2026: {verdict}")
    if not failures:
        write_pointer(FOLDER, "idx-2026")
        log.record("promoted", index="idx-2026",
                   pointer_from="idx-2025")
    lines.append(f"Live pointer: {read_pointer(FOLDER)}")
    # The bad update: 2026 Clause 4.1 mislabelled as version 2025.
    points_bad = bad_candidate(FOLDER, corpus, vectors)
    old_bad = score(old, points_bad, questions)
    new_bad = score(new, points_bad, questions)
    pack_bad, _, reason_bad = probe(points_bad, questions, "G020", "2026")
    probes_bad_ok = bool(pack_bad and pack_bad[0]["version"] == "2026")
    failures_bad = gate(points_bad, 132, old_before, old_bad,
                        probes_bad_ok)
    lines += ["", "Bad update drill (labelled): 2026 Clause 4.1 "
              "upserted with payload version 2025",
              show("old, idx-2026-bad", old_bad),
              show("new, idx-2026-bad", new_bad),
              "Gate on idx-2026-bad: FAIL",
              *[f"  - {failure}" for failure in failures_bad],
              f"Live pointer stays: {read_pointer(FOLDER)}"]
    log.record("gate_result", index="idx-2026-bad", verdict="FAIL",
               failures=failures_bad)
    # The worse day: promoted by hand, then rolled back.
    write_pointer(FOLDER, "idx-2026-bad")
    pack_served, _, _ = probe(points_bad, questions, "G068", "2025")
    served = citation(pack_served[0]) if pack_served else "refused"
    amount = ("USD 500,000" if pack_served
              and "500,000" in pack_served[0]["text"] else "?")
    log.record("answer_served", index="idx-2026-bad", question="G068",
               citations=[citation(item) for item in pack_served])
    write_pointer(FOLDER, "idx-2026")
    log.record("rollback", pointer_from="idx-2026-bad",
               pointer_to="idx-2026",
               reason="gate failure found after manual promotion")
    pack_fixed, _, _ = probe(points_after, questions, "G068", "2025")
    fixed = citation(pack_fixed[0]) if pack_fixed else "refused"
    fixed_amount = ("USD 300,000" if pack_fixed
                    and "300,000" in pack_fixed[0]["text"] else "?")
    lines += ["", "Simulated manual promotion of the bad candidate:",
              "  G068 (2025 annual limit) served from idx-2026-bad:",
              f"    {served}, text says {amount}",
              f"Rollback: pointer -> {read_pointer(FOLDER)} "
              "(nothing deleted; bad version kept for inspection)",
              f"  G068 served again: {fixed}, text says {fixed_amount}",
              "", "Audit log (workspace/qdrant-ch13-regression/"
              "audit-log.jsonl):"]
    lines += ["  " + format_entry(entry) for entry in log.entries()]
    return "\n".join(lines) + "\n"

if __name__ == "__main__":
    output = demo()
    print(output, end="")
    if "--record" in sys.argv:
        RECORDING.parent.mkdir(parents=True, exist_ok=True)
        RECORDING.write_text(output, encoding="utf-8")
        print(f"[recorded to {RECORDING.name}]")
