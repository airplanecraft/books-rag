"""Answer with citations, ask, or refuse: the first state graph.
Book: Chapter 8, section 8.3
Run: python3 ch08/answer_graph.py
"""
from __future__ import annotations
import os, sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
RECORDING = ROOT / "recordings" / "ch08-answer-graph.txt"
if __name__ == "__main__" and os.environ.get("OFFLINE") == "1":
    print(RECORDING.read_text(encoding="utf-8"), end=""); sys.exit(0)

import textwrap
from functools import partial
sys.path.insert(0, str(Path(__file__).parent))
from chat_model import CHAT_MODEL, QwenChat
from evidence_pack import EMBED_MODEL, assemble_pack
from nodes import (State, ask_version, generate, parse_question, refuse,
                   retrieve, verify)

QUESTIONS = [
    "My Family Health policy is the 2024 version. How long is the illness waiting period?",
    "How long is the waiting period on my policy?",
    "My Family Health policy is the 2024 version. Does it cover my dog's vet bills?",
    "My Family Health policy is the 2032 version. How long is the illness waiting period?",
]


# region: graph
def make_graph(chat_model=None, pack_fn=assemble_pack):
    """Wire the nodes. Each conditional edge is a plain function of
    the state: missing version asks first, an empty pack refuses
    without a model call, a failed check refuses instead of
    answering. The model never chooses the route."""
    from langgraph.graph import END, START, StateGraph
    graph = StateGraph(State)
    graph.add_node("parse_question", parse_question)
    graph.add_node("ask_version", ask_version)
    graph.add_node("retrieve", partial(retrieve, pack_fn=pack_fn))
    graph.add_node("generate", partial(generate, chat_model=chat_model or QwenChat()))
    graph.add_node("verify_answer", verify)
    graph.add_node("refuse", refuse)
    graph.add_edge(START, "parse_question")
    graph.add_conditional_edges(
        "parse_question",
        lambda s: "retrieve" if s["version"] and s["product"] else "ask_version",
        ["retrieve", "ask_version"])
    graph.add_conditional_edges(
        "retrieve", lambda s: "generate" if s["evidence"] else "refuse",
        ["generate", "refuse"])
    graph.add_edge("generate", "verify_answer")
    graph.add_conditional_edges(
        "verify_answer",
        lambda s: "refuse" if s["failures"] or s["answer"].get("refused") else END,
        ["refuse", END])
    graph.add_edge("ask_version", END)
    graph.add_edge("refuse", END)
    return graph.compile()
# endregion

def show(result: dict) -> list[str]:
    lines = [f"Question: {result['question']}",
             f"Path: {' -> '.join(result['visited'])}"]
    if "retrieve" in result["visited"]:
        lines.append("Evidence pack:" if result["evidence"] else "Evidence pack: empty")
        lines += [f"  {i['label']} {i['product']} {i['version']} clause "
                  f"{i['clause_id']} page {i['page']} score {i['score']:.3f}"
                  for i in result["evidence"]]
        if result.get("kept_out"):
            lines.append(f"Kept out of the pack: {', '.join(result['kept_out'])}")
    if result.get("route") == "asked":
        lines.append("Route: asked.")
        lines += textwrap.wrap(result["reason"], 88)
    elif result.get("route") == "refused":
        lines.append(f"Route: refused, because {result['reason']}.")
        lines += [f"  check failed: {f}" for f in result.get("failures", [])]
        labels = ", ".join(i["label"] for i in result.get("evidence", [])) or "none"
        lines.append(f"  Handover: question, {result['product']} "
                     f"{result['version']}, pack {labels}, to a person.")
    else:
        answer = result["answer"]
        cites = "; ".join(f"{c['product']} {c['version']} clause {c['clause_id']} "
                          f"page {c['page']}" for c in answer["citations"])
        lines += ["Route: answered. Citation check passed."]
        lines += textwrap.wrap(f"Answer: {answer['answer']}", 88)
        lines.append(f"Citations: {cites}")
        if str(answer.get("next_step") or "").strip():
            lines += textwrap.wrap(f"Next step: {answer['next_step']}", 88)
    return lines

def demo() -> str:
    graph = make_graph()
    lines = [f"Chat model: {CHAT_MODEL} (think false, temperature 0). "
             f"Embedding: {EMBED_MODEL}.", ""]
    for question in QUESTIONS:
        result = graph.invoke({"question": question})
        result.setdefault("route", "answered")
        lines += show(result) + [""]
    return "\n".join(lines).rstrip() + "\n"

if __name__ == "__main__":
    output = demo(); print(output, end="")
    if "--record" in sys.argv:
        RECORDING.parent.mkdir(parents=True, exist_ok=True)
        RECORDING.write_text(output, encoding="utf-8")
        print(f"[recorded to {RECORDING.name}]")
