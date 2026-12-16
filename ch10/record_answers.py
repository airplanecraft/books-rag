"""Run the chapter 8 system on the gold subset; save every answer.
Book: Chapter 10, section 10.2
Run: python3 ch10/record_answers.py
"""
from __future__ import annotations
import os, sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
RECORDING = ROOT / "recordings" / "ch10-record-answers.txt"
if __name__ == "__main__" and os.environ.get("OFFLINE") == "1":
    print(RECORDING.read_text(encoding="utf-8"), end=""); sys.exit(0)

import json, re, time, yaml
sys.path.insert(0, str(Path(__file__).parent))
from answer_system import CHAT_MODEL, EMBED_MODEL, assemble_pack, draft_answer
from check import verify_answer
HERE = Path(__file__).parent; ANSWERS = HERE / "answers.json"


# region: run-one
def run_one(question: dict, stage: int, given_version: str = "") -> dict:
    """One question through chapter 8's routes. Product given as
    context; version read from the text unless supplied."""
    started = time.time()
    found = re.search(r"\b(20\d\d)\b", question["question_en"])
    version = given_version or (found.group(1) if found else "")
    record = {"id": question["id"], "category": question["category"],
              "stage": stage, "question": question["question_en"],
              "product": question["product"], "version_read": version,
              "route": "", "reason": "", "pack": [], "kept_out": [],
              "draft": None, "failures": []}
    if not version:
        record["route"] = "asked"
        record["reason"] = "no version named in the question"
    else:
        pack, kept_out, empty_reason = assemble_pack(
            question["question_en"], question["product"], version)
        record["pack"], record["kept_out"] = pack, kept_out
        if not pack:
            record["route"] = "refused"
            record["reason"] = empty_reason
        else:
            draft = draft_answer(question["question_en"], version, pack)
            record["draft"] = draft
            if draft.get("unparseable"):
                record["failures"] = ["reply was not the structured shape"]
            else:
                record["failures"] = verify_answer(draft, pack, version)
            if draft.get("refused"):
                record["route"] = "refused"
                record["reason"] = "the draft refused: evidence does not answer"
            elif record["failures"]:
                record["route"] = "refused"
                record["reason"] = "the draft failed the citation check"
            else:
                record["route"] = "answered"
    record["seconds"] = round(time.time() - started, 1)
    return record
# endregion


def save(records: list) -> None:
    ANSWERS.write_text(json.dumps({"system": "chapter 8, unchanged",
        "chat_model": CHAT_MODEL, "embedding_model": EMBED_MODEL,
        "think": False, "temperature": 0, "records": records},
        indent=1) + "\n", encoding="utf-8")


def demo() -> str:
    gold = yaml.safe_load((HERE / "gold_subset.yaml").read_text("utf-8"))
    questions = gold["questions"]
    # Save after every question; resume from the saved file, so a
    # crashed model server cannot take twenty answers with it.
    records = (json.loads(ANSWERS.read_text("utf-8"))["records"]
               if ANSWERS.exists() else [])
    done = {(r["id"], r["stage"]) for r in records}
    for question in questions:
        if (question["id"], 1) in done:
            continue
        record = run_one(question, stage=1)
        records.append(record); save(records)
        print(record["id"], record["route"], record["seconds"], flush=True)
    # Stage two: refusal questions again, version supplied (see brief).
    for question in questions:
        if question["category"] == "no_answer_refuse" \
                and (question["id"], 2) not in done:
            record = run_one(question, stage=2, given_version="2024")
            records.append(record); save(records)
            print(record["id"], "stage2", record["route"],
                  record["seconds"], flush=True)
    order = {q["id"]: n for n, q in enumerate(questions)}
    records.sort(key=lambda r: (r["stage"], order[r["id"]])); save(records)
    def route_counts(rows: list) -> str:
        return ", ".join(f"{route} {sum(r['route'] == route for r in rows)}"
                         for route in ("answered", "asked", "refused")
                         if any(r["route"] == route for r in rows))
    lines = [f"Chat model: {CHAT_MODEL} (think false, temperature 0). "
             f"Embedding: {EMBED_MODEL}.", f"Subset: {len(questions)} gold "
             "questions, first N per category; compare and multi-hop "
             "excluded (chapter 12).",
             "Product given as context; version read from the question.", ""]
    for category in dict.fromkeys(q["category"] for q in questions):
        rows = [r for r in records if r["category"] == category
                and r["stage"] == 1]
        lines.append(f"  {category:<24} {len(rows):>2} questions: "
                     f"{route_counts(rows)}")
    stage2 = [r for r in records if r["stage"] == 2]
    lines += ["", "Refusal questions, stage two (version 2024 supplied): "
              f"{route_counts(stage2)}.", f"Saved {len(records)} records "
              "to ch10/answers.json; scoring reads only that file."]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    output = demo(); print(output, end="")
    if "--record" in sys.argv:
        RECORDING.parent.mkdir(parents=True, exist_ok=True)
        RECORDING.write_text(output, encoding="utf-8")
        print(f"[recorded to {RECORDING.name}]")
