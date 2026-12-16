"""Grade, rewrite, generate, verify, pause, refuse: the endings.
Book: Chapter 15, section 15.2
Run: python3 ch15/claims_desk.py
"""
from __future__ import annotations
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from desk_check import repair_versions, verify_answer
from desk_guards import guard_rewrite
from desk_model import draft_answer, rewrite_query
from desk_nodes import State, visited
from desk_retrieve import with_text
from desk_pack import grade_retrieval

def grade(state: State) -> dict:
    failures = grade_retrieval(state["evidence"], state["versions"])
    attempt = {"number": len(state["attempts"]) + 1,
               "query": state["query"], "failures": failures}
    return {"grade_failures": failures,
            "attempts": state["attempts"] + [attempt],
            "visited": visited(state, "grade_retrieval")}

def rewrite(state: State, chat_model, rewrite_fn=rewrite_query) -> dict:
    """One guarded rewrite; either way the retry is spent."""
    rewritten = rewrite_fn(chat_model, state["question"])
    failures = guard_rewrite(state["question"], state["query"], rewritten)
    attempts = [dict(attempt) for attempt in state["attempts"]]
    attempts[-1]["rewrite"] = rewritten
    attempts[-1]["rewrite_failures"] = failures
    return {"query": state["query"] if failures else rewritten,
            "retries": state["retries"] + 1, "attempts": attempts,
            "visited": visited(state, "rewrite_query")}

def generate(state: State, chat_model, draft_fn=draft_answer) -> dict:
    return {"answer": draft_fn(chat_model, state["question"],
                               state["evidence"], state["versions"]),
            "visited": visited(state, "generate")}

# region: verify-human
def verify(state: State) -> dict:
    """Repair the shape fault, log it, then run the full check."""
    answer = dict(state["answer"])
    if answer.get("unparseable"):
        return {"answer": answer, "repairs": state.get("repairs", []),
                "failures": ["the model reply was not the structured shape"],
                "visited": visited(state, "verify_answer")}
    repairs = repair_versions(answer, state["evidence"], state["versions"])
    failures = verify_answer(answer, with_text(state["evidence"]),
                             state["versions"])
    return {"answer": answer,
            "repairs": state.get("repairs", []) + repairs,
            "failures": failures,
            "visited": visited(state, "verify_answer")}

def human_review(state: State) -> dict:
    """Pause before issuing facts on a claim-decision question."""
    from langgraph.types import interrupt
    decision = interrupt({
        "ask": "Approve issuing these clause facts, or refuse? "
               "The claim decision is not the system's to make.",
        "question": state["question"],
        "pack": [f"{i['product']} {i['version']} clause {i['clause_id']} "
                 f"page {i['page']}" for i in state["evidence"]],
        "draft": state["answer"].get("answer", "")})
    return {"human_decision": decision,
            "visited": visited(state, "human_review")}

def finish(state: State) -> dict:
    if state["human_decision"].get("decision") == "approve":
        return {"ending": "answered",
                "reason": "facts approved by a person; whether this "
                          "claim is paid stays with the claims team",
                "visited": visited(state, "finish")}
    return {"ending": "refused",
            "reason": "a person refused issuing; handed over with the "
                      "question, pack, and draft",
            "visited": visited(state, "finish")}
# endregion

def refuse(state: State) -> dict:
    if state.get("ending") == "refused" and state.get("reason"):
        reason = state["reason"]
    elif state.get("grade_failures"):
        reason = (f"retrieval still graded weak after "
                  f"{state['retries']} rewrite(s)")
    elif state.get("failures"):
        reason = "the draft failed the citation check"
    else:
        reason = "the evidence does not answer this question"
    return {"ending": "refused", "reason": reason,
            "visited": visited(state, "refuse")}
