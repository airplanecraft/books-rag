"""Graph nodes for harder questions: plain functions of state.
Book: Chapter 12, section 12.5
Run: python3 ch12/rewrite_retry.py
"""
from __future__ import annotations
import sys
from pathlib import Path
from typing import TypedDict

sys.path.insert(0, str(Path(__file__).parent))
from check import guard_rewrite, verify_answer
from model_calls import QwenChat, draft_answer, rewrite_query, split_question
from packs import embed_texts, grade_retrieval, merge_packs, side_pack
from routes import CLARIFY, combine_pack, compare_pack, route_for

RETRY_LIMIT = 2
class State(TypedDict, total=False):
    question: str
    product: str
    route: str
    versions: list
    query: str
    retries: int
    evidence: list
    subquestions: list
    dropped: list
    attempts: list
    grade_failures: list
    answer: dict
    failures: list
    reason: str
    ending: str
    visited: list

def visited(state: State, node: str) -> list:
    return state.get("visited", []) + [node]

def parse_route(state: State) -> dict:
    route, versions = route_for(state["question"])
    return {"route": route, "versions": versions,
            "query": state["question"], "retries": 0, "attempts": [],
            "visited": visited(state, "parse_route")}

def clarify(state: State) -> dict:
    return {"ending": "clarified", "reason": CLARIFY,
            "visited": visited(state, "clarify")}

def retrieve(state: State, chat_model, embed_fn, split_fn,
             retrieve_fn) -> dict:
    """One retrieval attempt. First combine splits and merges; a
    retry retrieves the rewritten query. Pools never widen."""
    update = {"visited": visited(state, "retrieve")}
    if retrieve_fn is not None:
        update["evidence"] = retrieve_fn(state)
        return update
    if state["route"] == "compare":
        update["evidence"] = compare_pack(
            state["query"], state["product"], state["versions"], embed_fn)
    elif state["retries"] == 0:
        subquestions = split_fn(chat_model, state["question"])
        pack, kept, dropped = combine_pack(
            state["question"], state["product"], state["versions"][0],
            subquestions, embed_fn)
        update.update({"evidence": pack, "subquestions": kept,
                       "dropped": dropped})
    else:
        vector = embed_fn([state["query"]])[0]
        update["evidence"] = merge_packs([side_pack(
            vector, state["product"], state["versions"][0], top=5,
            source="rewritten query")], cap=5)
    return update

def grade(state: State) -> dict:
    failures = grade_retrieval(state["evidence"], state["versions"])
    attempt = {"number": len(state["attempts"]) + 1,
               "query": state["query"], "failures": failures}
    return {"grade_failures": failures,
            "attempts": state["attempts"] + [attempt],
            "visited": visited(state, "grade_retrieval")}

def rewrite(state: State, chat_model, rewrite_fn) -> dict:
    """One guarded rewrite; either way the retry is spent."""
    rewritten = rewrite_fn(chat_model, state["question"])
    failures = guard_rewrite(state["question"], state["query"], rewritten)
    attempts = [dict(attempt) for attempt in state["attempts"]]
    attempts[-1]["rewrite"] = rewritten
    attempts[-1]["rewrite_failures"] = failures
    return {"query": state["query"] if failures else rewritten,
            "retries": state["retries"] + 1, "attempts": attempts,
            "visited": visited(state, "rewrite_query")}

def generate(state: State, chat_model, draft_fn) -> dict:
    return {"answer": draft_fn(chat_model, state["question"],
                               state["evidence"], state["versions"]),
            "visited": visited(state, "generate")}

def verify(state: State) -> dict:
    if state["answer"].get("unparseable"):
        failures = ["the model reply was not the structured shape"]
    else:
        failures = verify_answer(state["answer"], state["evidence"],
                                 state["versions"])
    return {"failures": failures,
            "visited": visited(state, "verify_answer")}

def refuse(state: State) -> dict:
    if state.get("grade_failures"):
        reason = (f"retrieval still graded weak after "
                  f"{state['retries']} rewrite(s)")
    elif state.get("failures"):
        reason = "the draft failed the citation check"
    else:
        reason = "the evidence does not answer this question"
    return {"ending": "refused", "reason": reason,
            "visited": visited(state, "refuse")}


