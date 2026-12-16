"""Run the answer subset through the graph and score it.
Book: Chapter 15, section 15.3
Run: python3 ch15/acceptance.py
"""
from __future__ import annotations
import json, sys, time
from pathlib import Path

import yaml
sys.path.insert(0, str(Path(__file__).parent))
from answer_measures import answer_measures, clause_pages
from desk_graph import make_graph
from desk_model import CHAT_MODEL
from desk_retrieval import EMBED_MODEL

HERE = Path(__file__).parent
RESULTS = HERE / "acceptance-results.json"

def run_one(graph, question: dict, stage: int) -> dict:
    """One subset question through the assembled graph. A clarify
    pause is scored as asked, without resuming. A human-review
    pause is scored as not issued. Stage two supplies version
    2024, as chapter 10 did for refusal questions."""
    started = time.time()
    state = {"question": question["question_en"], "role": "agent",
             "product": question["product"]}
    if stage == 2:
        state["versions"] = ["2024"]
    config = {"configurable": {"thread_id":
              f"acceptance-{question['id']}-{stage}"}}
    result = graph.invoke(state, config)
    ending = result.get("ending", "answered")
    if "__interrupt__" in result:
        payload = result["__interrupt__"][0].value
        ending = "asked" if "Which policy version" in payload["ask"] \
            else "human_review"
    return {"id": question["id"], "category": question["category"],
            "stage": stage, "question": question["question_en"],
            "ending": ending, "reason": result.get("reason", ""),
            "pack": result.get("evidence", []),
            "kept_out": result.get("kept_out", []),
            "draft": result.get("answer"),
            "repairs": result.get("repairs", []),
            "failures": result.get("failures", []),
            "grade_failures": result.get("grade_failures", []),
            "retries": result.get("retries", 0),
            "visited": result.get("visited", []),
            "seconds": round(time.time() - started, 1)}

def answer_records() -> list[dict]:
    gold = yaml.safe_load((HERE / "gold_subset.yaml").read_text("utf-8"))
    questions = gold["questions"]
    from langgraph.checkpoint.memory import MemorySaver
    graph = make_graph(checkpointer=MemorySaver())
    records = (json.loads(RESULTS.read_text("utf-8"))["records"]
               if RESULTS.exists() else [])
    done = {(r["id"], r["stage"]) for r in records}
    todo = [(q, 1) for q in questions] + [
        (q, 2) for q in questions if q["category"] == "no_answer_refuse"]
    for question, stage in todo:
        if (question["id"], stage) in done:
            continue
        record = run_one(graph, question, stage)
        records.append(record)
        RESULTS.write_text(json.dumps(
            {"system": "chapter 15 assembled graph, switches off",
             "chat_model": CHAT_MODEL, "embedding_model": EMBED_MODEL,
             "think": False, "temperature": 0, "records": records},
            indent=1) + "\n", encoding="utf-8")
        print(record["id"], stage, record["ending"], record["seconds"],
              flush=True)
    order = {q["id"]: n for n, q in enumerate(questions)}
    records.sort(key=lambda r: (r["stage"], order[r["id"]]))
    return records

def answer_lines(records: list[dict]) -> list[str]:
    gold = yaml.safe_load((HERE / "gold_subset.yaml").read_text("utf-8"))
    questions = {q["id"]: q for q in gold["questions"]}
    measures = answer_measures(questions, records, clause_pages())
    baseline = json.loads((HERE / "baseline.json").read_text("utf-8"))
    labels = [("citation_support", "citation support (per citation)"),
              ("answers_fully_supported", "answers fully supported"),
              ("number_precision", "number precision"),
              ("number_coverage", "number coverage"),
              ("version_declaration", "version declaration correct"),
              ("answered_when_answerable", "answered when answerable"),
              ("refusal_stage_two", "refused when unanswerable (stage two)"),
              ("clarification", "asked when version unknown")]
    chapter10 = {"citation_support": "23/24", "answers_fully_supported":
                 "22/23", "number_precision": "12/12", "number_coverage":
                 "12/20", "version_declaration": "14/23",
                 "answered_when_answerable": "14/24",
                 "refusal_stage_two": "5/6", "clarification": "6/6"}
    lines = ["", "Answer layer: chapter 10's 36-question subset through",
             "the assembled graph, switches off. Compare and multi-hop",
             "are chapter 12's scorecard, not re-run here.", "",
             f"{'measure':<42} {'assembled':>10} {'chapter 10':>11}"]
    for key, label in labels:
        part, whole = measures[key]
        lines.append(f"{label:<42} {part}/{whole:<7} "
                     f"{chapter10[key]:>11}")
    lines += [f"Drafts scored: {measures['drafts']}. "
              f"Version repairs logged: {measures['repairs']}.", "",
              "Regression gate against chapter 10's baseline:"]
    gate_pass = True
    for key, base in baseline["gated"].items():
        part, whole = measures[key]
        value = part / whole if whole else 0.0
        passed = value + 1e-9 >= base
        gate_pass = gate_pass and passed
        lines.append(f"  {'PASS' if passed else 'FAIL'}  {key}: "
                     f"{value:.3f} against baseline {base:.3f}")
    lines.append("Gate: " + ("PASS. No gated measure went backwards."
                  if gate_pass else
                  "FAIL. Undo the change, or record the trade-off."))
    return lines

