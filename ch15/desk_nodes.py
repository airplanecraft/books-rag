"""Graph nodes for the claims desk: plain functions of state.
Book: Chapter 15, section 15.2
Run: python3 ch15/claims_desk.py
"""
from __future__ import annotations
import sys
from pathlib import Path
from typing import TypedDict

sys.path.insert(0, str(Path(__file__).parent))
from desk_guards import claim_decision, redact, years_named

RETRY_LIMIT = 2
CLARIFY = ("Which policy version applies to you? Name the year your "
           "policy was sold under, or the date you bought or renewed "
           "it. The answer differs by version, so answering now would "
           "mean guessing which contract you hold.")

class State(TypedDict, total=False):
    question: str        # redacted at intake, never the original
    role: str            # session facts, never from question text
    product_line: str
    rider: bool
    product: str
    versions: list
    route: str
    claim_decision: bool
    query: str
    retries: int
    evidence: list       # pointers and scores, no clause text
    kept_out: list
    subquestions: list
    dropped: list
    attempts: list
    grade_failures: list
    answer: dict
    repairs: list
    failures: list
    reason: str
    ending: str
    human_decision: dict
    visited: list

def visited(state: State, node: str) -> list:
    return state.get("visited", []) + [node]

def session_of(state: State) -> dict:
    return {"role": state.get("role", "agent"),
            "product_line": state.get("product_line", ""),
            "rider": state.get("rider", False)}

# region: parse-clarify
def parse_question(state: State) -> dict:
    """Redact, read the years by rule, flag claim decisions. No year
    and no supplied version means clarify. Two years mean compare.
    One year means combine, however many clauses the answer needs.
    The model never picks the route."""
    question = redact(state["question"])
    versions = state.get("versions") or years_named(question)
    if not versions:
        route = "clarify"
    elif len(versions) >= 2:
        route, versions = "compare", versions[:2]
    else:
        route = "combine"
    return {"question": question, "versions": versions, "route": route,
            "product": state.get("product", "family-health"),
            "claim_decision": claim_decision(question),
            "query": question, "retries": 0, "attempts": [],
            "repairs": [], "visited": visited(state, "parse_question")}

def clarify(state: State) -> dict:
    """Pause and ask for the missing version. The resume value is
    data from the asker or the desk, checked by rule: a year in
    range continues the run, anything else refuses. Guessing the
    newest wording is the one move this node exists to prevent."""
    from langgraph.types import interrupt
    reply = interrupt({"ask": CLARIFY, "question": state["question"]})
    years = years_named(str(reply.get("version", "")))
    if not years:
        return {"ending": "refused", "route": "clarify",
                "reason": "no applicable version was supplied",
                "visited": visited(state, "clarify")}
    return {"versions": years[:1], "route": "combine",
            "visited": visited(state, "clarify")}
# endregion
