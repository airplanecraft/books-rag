"""The graph state and its six nodes: plain functions of state.
Book: Chapter 8, section 8.3
Run: python3 ch08/answer_graph.py
"""
from __future__ import annotations
import re, sys
from pathlib import Path
from typing import TypedDict

sys.path.insert(0, str(Path(__file__).parent))
from chat_model import draft_answer
from verify_citations import verify_answer

# region: state
class State(TypedDict, total=False):
    question: str
    product: str
    version: str
    evidence: list
    kept_out: list
    answer: dict
    failures: list
    reason: str
    route: str
    visited: list

def visited(state: State, node: str) -> list:
    return state.get("visited", []) + [node]

def parse_question(state: State) -> dict:
    found = re.search(r"\b(20\d\d)\b", state["question"])
    product = "family-health" if "family health" in \
        state["question"].lower() else ""
    return {"product": product, "version": found.group(1) if found else "",
            "visited": visited(state, "parse_question")}

def ask_version(state: State) -> dict:
    return {"route": "asked", "visited": visited(state, "ask_version"),
            "reason": "Which policy version applies? The waiting period "
                      "differs by version, so name the year your policy "
                      "was sold under."}

def retrieve(state: State, pack_fn) -> dict:
    pack, kept_out, empty_reason = pack_fn(
        state["question"], state["product"], state["version"])
    return {"evidence": pack, "kept_out": kept_out, "reason": empty_reason,
            "visited": visited(state, "retrieve")}

# endregion

# region: check-nodes
def generate(state: State, chat_model) -> dict:
    return {"answer": draft_answer(state, chat_model),
            "visited": visited(state, "generate")}

def verify(state: State) -> dict:
    if state["answer"].get("unparseable"):
        failures = ["the model reply was not the structured shape"]
    else:
        failures = verify_answer(state["answer"], state["evidence"],
                                 state["version"])
    return {"failures": failures, "visited": visited(state, "verify_answer")}

def refuse(state: State) -> dict:
    if not state.get("evidence"):
        reason = state.get("reason") or "there is no evidence to answer from"
    elif state.get("failures"):
        reason = "the draft failed the citation check"
    else:
        reason = "the evidence does not answer this question"
    return {"route": "refused", "reason": reason,
            "visited": visited(state, "refuse")}
# endregion
