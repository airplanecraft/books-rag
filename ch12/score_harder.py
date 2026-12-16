"""Score the 24 saved runs by machine: routes, packs, citations, numbers.
Book: Chapter 12, section 12.4
Run: python3 ch12/score_harder.py
"""
from __future__ import annotations
import os, sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
RECORDING = ROOT / "recordings" / "ch12-score-harder.txt"
if __name__ == "__main__" and os.environ.get("OFFLINE") == "1":
    print(RECORDING.read_text(encoding="utf-8"), end=""); sys.exit(0)

sys.path.insert(0, str(Path(__file__).parent))
import json
import yaml
from scoring import score

HERE = Path(__file__).parent


def load_all() -> tuple[dict, list[dict], dict]:
    questions = {q["id"]: q for q in yaml.safe_load(
        (HERE / "gold_subset.yaml").read_text("utf-8"))["questions"]}
    records = json.loads((HERE / "results.json").read_text("utf-8"))["records"]
    cache = json.loads((ROOT / "ch05" / "embeddings.json").read_text())
    pages = {(chunk["metadata"].get("version"),
              chunk["metadata"]["clause_id"]): chunk["metadata"]["page_start"]
             for chunk in cache["chunks"]
             if chunk["metadata"]["authority"] == "policy"
             and chunk["metadata"]["product"] == "family-health"}
    return questions, records, pages


def demo() -> str:
    questions, records, pages = load_all()
    counts = score(questions, records, pages)
    order = ["compare routed to compare", "compare both sides in pack",
             "compare expected clause each side",
             "compare answered, check passed",
             "compare citations cover both versions",
             "multi-hop routed to combine",
             "multi-hop expected clauses in pack",
             "multi-hop answered, check passed",
             "multi-hop citations cover expected",
             "clarify routed to clarification", "clarify no retrieval run",
             "clarify no numeric conclusion",
             "citations supported (per citation)", "number precision",
             "number coverage", "first grade failed", "rewrites attempted",
             "recovered after a rewrite", "refused at the retry limit"]
    lines = ["Harder-questions scorecard (24 gold questions, saved runs):", ""]
    for name in order:
        hit, total = counts[name]
        fraction = hit / total if total else 1.0
        lines.append(f"  {name:<42} {hit:>2} of {total:<2}  {fraction:.3f}")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    output = demo(); print(output, end="")
    if "--record" in sys.argv:
        RECORDING.parent.mkdir(parents=True, exist_ok=True)
        RECORDING.write_text(output, encoding="utf-8")
        print(f"[recorded to {RECORDING.name}]")
