"""Run all 24 compare, combine, and clarify gold questions; save every run.
Book: Chapter 12, section 12.4
Run: python3 ch12/gold_run.py
"""
from __future__ import annotations
import os, sys, time
from pathlib import Path

ROOT = Path(__file__).parent.parent
RECORDING = ROOT / "recordings" / "ch12-gold-run.txt"
if __name__ == "__main__" and os.environ.get("OFFLINE") == "1":
    print(RECORDING.read_text(encoding="utf-8"), end=""); sys.exit(0)

import json
sys.path.insert(0, str(Path(__file__).parent))
import yaml
from model_calls import CHAT_MODEL
from packs import EMBED_MODEL
from harder_graph import make_graph, run_question

HERE = Path(__file__).parent
RESULTS = HERE / "results.json"


def load_questions() -> list[dict]:
    data = yaml.safe_load((HERE / "gold_subset.yaml").read_text("utf-8"))
    return data["questions"]


def load_results() -> dict:
    if RESULTS.exists():
        return json.loads(RESULTS.read_text("utf-8"))
    return {"meta": {}, "records": []}


def save_results(results: dict) -> None:
    RESULTS.write_text(json.dumps(results, indent=1) + "\n", encoding="utf-8")


def record_of(question: dict, result: dict, seconds: float) -> dict:
    """One saved run. Pack texts stay out; labels, scores, and
    provenance are enough to re-score offline."""
    return {
        "id": question["id"], "category": question["category"],
        "question": question["question_en"], "route": result["route"],
        "versions": result["versions"], "ending": result["ending"],
        "reason": result.get("reason", ""),
        "subquestions": result.get("subquestions", []),
        "dropped": result.get("dropped", []),
        "attempts": result.get("attempts", []),
        "retries": result.get("retries", 0),
        "pack": [{key: item[key] for key in
                  ("label", "product", "version", "clause_id", "page",
                   "score", "source")}
                 for item in result.get("evidence", [])],
        "answer": result.get("answer"),
        "failures": result.get("failures", []),
        "visited": result["visited"], "seconds": round(seconds, 2),
    }


def demo() -> str:
    questions = load_questions()
    results = load_results()
    done = {record["id"] for record in results["records"]}
    graph = make_graph()
    for question in questions:
        if question["id"] in done:
            continue
        start = time.time()
        result = run_question(graph, question["question_en"],
                              question["product"])
        results["records"].append(
            record_of(question, result, time.time() - start))
        results["records"].sort(key=lambda record: record["id"])
        save_results(results)  # save after every question; resume is free
        print(f"{question['id']} {result['route']} {result['ending']}",
              file=sys.stderr, flush=True)
    results["meta"] = {
        "subset": "24 gold questions: compare 10, multi-hop 8, clarify 6",
        "chat_model": CHAT_MODEL, "embedding_model": EMBED_MODEL,
        "think": False, "temperature": 0,
        "product": "given as context; versions read from the question",
    }
    save_results(results)
    lines = [f"Chat model: {CHAT_MODEL} (think false, temperature 0). "
             f"Embedding: {EMBED_MODEL}.",
             "Subset: all 24 gold questions of the three harder classes.",
             "Product given as context; versions read from the question.",
             ""]
    for category in ("cross_version_compare", "multi_hop",
                     "version_unknown_clarify"):
        records = [r for r in results["records"]
                   if r["category"] == category]
        endings = {}
        for record in records:
            endings[record["ending"]] = endings.get(record["ending"], 0) + 1
        summary = ", ".join(f"{name} {count}"
                            for name, count in sorted(endings.items()))
        lines.append(f"  {category:<26} {len(records):>2} questions: "
                     f"{summary}")
    lines += ["", "Every run saved to ch12/results.json for offline scoring."]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    output = demo(); print(output, end="")
    if "--record" in sys.argv:
        RECORDING.parent.mkdir(parents=True, exist_ok=True)
        RECORDING.write_text(output, encoding="utf-8")
        print(f"[recorded to {RECORDING.name}]")
