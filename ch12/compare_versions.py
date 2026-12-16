"""Compare, combine, clarify: one recorded run per route.
Book: Chapter 12, section 12.4
Run: python3 ch12/compare_versions.py
"""
from __future__ import annotations
import os, sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
RECORDING = ROOT / "recordings" / "ch12-compare-versions.txt"
if __name__ == "__main__" and os.environ.get("OFFLINE") == "1":
    print(RECORDING.read_text(encoding="utf-8"), end=""); sys.exit(0)

sys.path.insert(0, str(Path(__file__).parent))
from model_calls import CHAT_MODEL
from packs import EMBED_MODEL
from harder_graph import make_graph, run_question
from show import show

# One gold question per route, first in file order for its class:
# G037 compare, G048 combine, G061 clarify. Product is given as
# context, as at a claims desk where the policy is already open.
QUESTIONS = [
    ("Compare (gold G037):",
     "We renewed from the 2024 wording to 2025. What changed about "
     "the illness waiting period?"),
    ("Combine (gold G048):",
     "My 2025 outpatient bill is large. Walk me through deductible, "
     "co-payment and the outpatient cap together."),
    ("Clarify (gold G061):",
     "How long is the waiting period on my policy?"),
]


def demo() -> str:
    graph = make_graph()
    lines = [f"Chat model: {CHAT_MODEL} (think false, temperature 0). "
             f"Embedding: {EMBED_MODEL}.",
             "Product given as context: family-health.", ""]
    for label, question in QUESTIONS:
        lines.append(label)
        lines += show(run_question(graph, question)) + [""]
    return "\n".join(lines).rstrip() + "\n"


if __name__ == "__main__":
    output = demo(); print(output, end="")
    if "--record" in sys.argv:
        RECORDING.parent.mkdir(parents=True, exist_ok=True)
        RECORDING.write_text(output, encoding="utf-8")
        print(f"[recorded to {RECORDING.name}]")
