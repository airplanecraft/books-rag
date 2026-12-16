"""Land the 2026 wording on a live index without breaking the past.
Book: Chapter 13, section 13.2
Run: python3 ch13/update_index.py
"""
from __future__ import annotations
import json, os, shutil, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
ROOT = Path(__file__).parent.parent
RECORDING = ROOT / "recordings" / "ch13-update-index.txt"
if __name__ == "__main__" and os.environ.get("OFFLINE") == "1":
    print(RECORDING.read_text(encoding="utf-8"), end=""); sys.exit(0)

from audit import (AuditLog, format_entry, manifest,
                   read_pointer, write_pointer)
from corpus import load_corpus, load_vectors, new_chunks
from drills import build_pair
from pack import citation, describe, probe, question_vectors
from store import copy_index, delete_points, read_points

FOLDER = ROOT / "workspace" / "qdrant-ch13"

def counts(values: dict) -> str:
    return ", ".join(f"{key} {value}" for key, value in values.items())

def demo() -> str:
    corpus, vectors = load_corpus(), load_vectors()
    questions = question_vectors()
    points_before, points_after = build_pair(FOLDER, corpus, vectors)
    log = AuditLog(FOLDER / "audit-log.jsonl")
    man_before = manifest("idx-2025", "none", points_before,
                          "built from corpus before 2026")
    man_after = manifest("idx-2026", "idx-2025", points_after,
                         "upsert 24, status flip 23, delete 0")
    for man in (man_before, man_after):
        (FOLDER / f"manifest-{man['name']}.json").write_text(
            json.dumps(man, indent=1), encoding="utf-8")
    log.record("index_built", index="idx-2025",
               points=man_before["points"], hash=man_before["hash"])
    log.record("promoted", index="idx-2025", pointer_from="none")
    log.record("update_applied", index="idx-2026", parent="idx-2025",
               upserted=24, status_flipped=23, deleted=0,
               points=man_after["points"], hash=man_after["hash"])
    lines = ["Index update drill: the 2026 Family Health wording lands",
             f"Vectors: {vectors['model']}, cached from chapter 5; "
             "no model runs", "",
             f"Before: idx-2025 live, {man_before['points']} points, "
             f"hash {man_before['hash']}",
             "  versions " + counts(man_before["versions"]),
             "  status " + counts(man_before["statuses"]),
             describe("Probe G007 (2024 annual limit) before",
                      probe(points_before, questions, "G007", "2024")),
             describe("Probe G020 (2026 annual limit) before",
                      probe(points_before, questions, "G020", "2026")),
             "  kept out for G020: faq-family-health-web (faq), "
             "claiming every version", "",
             "Update applied to candidate copy idx-2026 "
             "(live index untouched):",
             "  upserted 24 points (22 clauses of 2026, "
             "direct-billing endorsement, brochure)",
             "  status flipped to superseded: 23 points "
             "(2025 wording, dental rider); deleted 0",
             f"  candidate: {man_after['points']} points, "
             f"hash {man_after['hash']}",
             "  versions " + counts(man_after["versions"]),
             "  status " + counts(man_after["statuses"]),
             "  132 = chapter 6's full-rebuild count "
             "(128 clauses + 4 supporting)", ""]
    for question_id, version in (("G007", "2024"), ("G020", "2026")):
        result = probe(points_after, questions, question_id, version)
        lines.append(describe(
            f"Probe {question_id} ({version} annual limit) after",
            result))
        log.record("answer_served", index="idx-2026",
                   question=question_id,
                   citations=[citation(item) for item in result[0]])
    lines.append("  kept out for G020: brochure and FAQ, below the "
                 "wording (Clause 9.2)")
    shown = probe(points_after, questions, "G051", "2025", rider=True)
    hidden = probe(points_after, questions, "G051", "2025", rider=False)
    billing = probe(points_after, questions, "G049", "2026")
    lines += ["", "Endorsement overlay (chapter 8 kept these out):",
              describe("G051 dental, rider on schedule", shown),
              describe("G051 dental, rider not shown", hidden),
              "  kept out: endorsement-2024-dental-rider "
              "(rider not shown on schedule)",
              describe("G049 network hospital 2026", billing)]
    for question_id, result in (("G051", shown), ("G049", billing)):
        log.record("answer_served", index="idx-2026",
                   question=question_id,
                   citations=[citation(item) for item in result[0]])
    copy_index(FOLDER / "idx-2026", FOLDER / "idx-drill")
    brochure = [chunk["metadata"] for chunk in new_chunks(corpus)
                if chunk["metadata"].get("doc_id")
                == "brochure-family-health-2026"]
    delete_points(FOLDER / "idx-drill", brochure)
    remaining = len(read_points(FOLDER / "idx-drill"))
    shutil.rmtree(FOLDER / "idx-drill")
    log.record("deletion_drill", index="idx-drill",
               deleted="brochure-family-health-2026",
               reason="withdrawn document drill", points=remaining,
               discarded=True)
    write_pointer(FOLDER, "idx-2026")
    log.record("promoted", index="idx-2026", pointer_from="idx-2025")
    lines += ["", f"Deletion drill (throwaway candidate): brochure "
              f"removed, {remaining} points, discarded", "",
              f"Promotion: pointer idx-2025 -> {read_pointer(FOLDER)}; "
              "idx-2025 kept on disk for rollback", "",
              "Audit log (workspace/qdrant-ch13/audit-log.jsonl):"]
    lines += ["  " + format_entry(entry) for entry in log.entries()]
    return "\n".join(lines) + "\n"

if __name__ == "__main__":
    output = demo()
    print(output, end="")
    if "--record" in sys.argv:
        RECORDING.parent.mkdir(parents=True, exist_ok=True)
        RECORDING.write_text(output, encoding="utf-8")
        print(f"[recorded to {RECORDING.name}]")
