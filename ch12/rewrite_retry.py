"""Grade the retrieval, rewrite the query, retry at most twice, then refuse.
Book: Chapter 12, section 12.5
Run: python3 ch12/rewrite_retry.py
"""
from __future__ import annotations
import os, sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
RECORDING = ROOT / "recordings" / "ch12-rewrite-retry.txt"
if __name__ == "__main__" and os.environ.get("OFFLINE") == "1":
    print(RECORDING.read_text(encoding="utf-8"), end=""); sys.exit(0)

sys.path.insert(0, str(Path(__file__).parent))
from harder_graph import RETRY_LIMIT, make_graph, run_question
from model_calls import CHAT_MODEL
from packs import EMBED_MODEL
from show import show

DRILLS = [
    "Tooth pain, who pays, on the 2024 or the 2025 Family Health policy?",
    "My 2024 Family Health policy. Does it cover my dog's vet bills?",
]


def demo() -> str:
    graph = make_graph()
    lines = [f"Chat model: {CHAT_MODEL} (think false, temperature 0). "
             f"Embedding: {EMBED_MODEL}.",
             f"Retry limit: {RETRY_LIMIT} rewrites, then refuse.", ""]
    labels = ["Drill 1: a vague compare question, both versions named.",
              "Drill 2: chapter 8's dog question, version named."]
    for label, question in zip(labels, DRILLS):
        lines.append(label)
        lines += show(run_question(graph, question)) + [""]
    return "\n".join(lines).rstrip() + "\n"


if __name__ == "__main__":
    output = demo(); print(output, end="")
    if "--record" in sys.argv:
        RECORDING.parent.mkdir(parents=True, exist_ok=True)
        RECORDING.write_text(output, encoding="utf-8")
        print(f"[recorded to {RECORDING.name}]")
