"""Acceptance: both verifications, the gate, one failure fixed.
Book: Chapter 15, section 15.3
Run: python3 ch15/acceptance.py
"""
from __future__ import annotations
import os, sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
RECORDING = ROOT / "recordings" / "ch15-acceptance.txt"
if __name__ == "__main__" and os.environ.get("OFFLINE") == "1":
    print(RECORDING.read_text(encoding="utf-8"), end=""); sys.exit(0)

import json
sys.path.insert(0, str(Path(__file__).parent))
from acceptance_run import answer_lines, answer_records
from acceptance_support import MAIN, load_gold, rank, retrieval_score, triple
from desk_check import repair_versions, verify_answer
from desk_guards import claim_decision
from desk_model import CHAT_MODEL
from desk_retrieval import EMBED_MODEL
CHAPTER9 = {"recall@5": "47/50", "recall@10": "47/50",
            "clause recall@5": "54/57", "MRR": "0.905",
            "version accuracy": "207/207"}
def percent(part: int, whole: int) -> str: return f"{part}/{whole}"

def retrieval_lines() -> list[str]:
    questions, vectors = load_gold()
    main = [q for q in questions if q["category"] in MAIN]
    runs = [rank(vectors[q["id"]], q["product"],
                 q["expected_versions"][0]) for q in main]
    score = retrieval_score(main, runs)
    rows = [("recall@5 (strict)", percent(score["recall5"], 50)),
            ("recall@10 (strict)", percent(score["recall10"], 50)),
            ("clause recall@5", percent(*score["clauses"])),
            ("MRR (top-10)", f"{score['mrr']:.3f}"),
            ("version accuracy (top-5)", percent(*score["version"])),
            ("supporting docs in top-5", f"{score['supporting']} entries")]
    lines = ["Retrieval layer: all 50 scored gold questions, cached",
             "vectors, agent permission plus version test. Chapter 9's",
             "filtered column beside it.", "",
             f"{'measure':<28} {'assembled':>14} {'chapter 9':>14}"]
    for label, value in rows:
        key = label.replace(" (strict)", "").replace(" (top-10)", "") \
                   .replace(" (top-5)", "")
        lines.append(f"{label:<28} {value:>14} "
                     f"{CHAPTER9.get(key, '43 entries'):>14}")
    compare = [q for q in questions
               if q["category"] == "cross_version_compare"]
    both = sides = 0
    for question in compare:
        found = []
        for version in question["expected_versions"]:
            hits = rank(vectors[question["id"]], question["product"],
                        version, k=5)
            want = (question["product"], version,
                    question["expected_clause_ids"][0])
            found.append(want in [triple(m) for _, m in hits])
        both += all(found); sides += sum(found)
    clarify = [q for q in questions
               if q["category"] == "version_unknown_clarify"]
    asked = sum(1 for q in clarify if not q["expected_versions"])
    lines += ["", f"Diagnostics: compare both clauses found {both}/10, "
              f"sides {sides}/20; clarify questions naming no version "
              f"{asked}/6, routed to clarify by rule."]
    return lines

# region: regression
def regression_lines() -> list[str]:
    """Replay chapter 10's saved drafts through the repair, the
    check, and the claim-decision gate. No model runs here."""
    saved = json.loads((ROOT / "ch10" / "answers.json")
                       .read_text(encoding="utf-8"))["records"]
    drafts = [r for r in saved if r["draft"]
              and not r["draft"].get("refused")]
    shape_faults = repaired = pass_after = kept_passing = 0
    human = []
    for record in drafts:
        draft = dict(record["draft"])
        versions = [record["version_read"]]
        was_passing = not record["failures"]
        if str(draft.get("version")) != versions[0]:
            shape_faults += 1
        repairs = repair_versions(draft, record["pack"], versions)
        repaired += bool(repairs)
        failures = verify_answer(draft, record["pack"], versions)
        if was_passing:
            kept_passing += not failures
        elif repairs and not failures:
            pass_after += 1
            if claim_decision(record["question"]):
                human.append(record["id"])
    lines = ["", "Failure regression: chapter 10's saved drafts replayed",
             "through repair, check, and claim gate.",
             f"Drafts replayed: {len(drafts)}. "
             f"Version-field shape faults: {shape_faults}.",
             f"Repairs applied and logged: {repaired}. "
             f"Refused drafts passing after repair: {pass_after}.",
             f"Previously passing drafts still passing: "
             f"{kept_passing} of {sum(1 for r in drafts if not r['failures'])}."]
    if human:
        lines.append("Repaired but claim-decision shaped, routed to a "
                     f"person, never issued: {', '.join(human)}.")
    return lines
# endregion

def demo() -> str:
    lines = [f"Chat model: {CHAT_MODEL} (think false, temperature 0). "
             f"Embedding: {EMBED_MODEL}.", ""]
    lines += retrieval_lines()
    lines += answer_lines(answer_records())
    lines += regression_lines()
    return "\n".join(lines) + "\n"

if __name__ == "__main__":
    output = demo(); print(output, end="")
    if "--record" in sys.argv:
        RECORDING.parent.mkdir(parents=True, exist_ok=True)
        RECORDING.write_text(output, encoding="utf-8")
        print(f"[recorded to {RECORDING.name}]")
