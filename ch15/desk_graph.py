"""Wire the claims-desk graph: routes, loop, pauses, endings.
Book: Chapter 15, section 15.2
Run: python3 ch15/claims_desk.py
"""
from __future__ import annotations
import sqlite3, sys
from functools import partial
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from desk_endings import finish, generate, grade, human_review, refuse, rewrite, verify
from desk_model import QwenChat
from desk_nodes import RETRY_LIMIT, State, clarify, parse_question
from desk_retrieve import retrieve
from desk_switches import DeskConfig

ROOT = Path(__file__).parent.parent
DB_PATH = ROOT / "workspace" / "ch15-checkpoints.sqlite"

def make_graph(checkpointer=None, chat_model=None, config=None,
               embed_fn=None, split_fn=None, rewrite_fn=None,
               draft_fn=None):
    """Wire the whole online line. Every conditional edge is a plain
    function of state: missing version clarifies, a weak grade
    rewrites under a limit, a failed check refuses, a claim
    decision pauses for a person. The model never chooses a route,
    and the filters and the check never relax."""
    from langgraph.graph import END, START, StateGraph
    chat = chat_model or QwenChat()
    config = config or DeskConfig()
    graph = StateGraph(State)
    graph.add_node("parse_question", parse_question)
    graph.add_node("clarify", clarify)
    retrieve_args = {"chat_model": chat, "desk_config": config}
    if embed_fn is not None:
        retrieve_args["embed_fn"] = embed_fn
    if split_fn is not None:
        retrieve_args["split_fn"] = split_fn
    graph.add_node("retrieve", partial(retrieve, **retrieve_args))
    graph.add_node("grade_retrieval", grade)
    graph.add_node("rewrite_query", partial(
        rewrite, chat_model=chat,
        **({"rewrite_fn": rewrite_fn} if rewrite_fn else {})))
    graph.add_node("generate", partial(
        generate, chat_model=chat,
        **({"draft_fn": draft_fn} if draft_fn else {})))
    graph.add_node("verify_answer", verify)
    graph.add_node("human_review", human_review)
    graph.add_node("finish", finish)
    graph.add_node("refuse", refuse)
    # region: graph
    graph.add_edge(START, "parse_question")
    graph.add_conditional_edges("parse_question", lambda s:
        "clarify" if s["route"] == "clarify" else "retrieve",
        ["clarify", "retrieve"])
    graph.add_conditional_edges("clarify", lambda s:
        "refuse" if s.get("ending") == "refused" else "retrieve",
        ["refuse", "retrieve"])
    graph.add_edge("retrieve", "grade_retrieval")
    graph.add_conditional_edges("grade_retrieval", lambda s:
        "generate" if not s["grade_failures"] else
        "rewrite_query" if s["retries"] < RETRY_LIMIT else "refuse",
        ["generate", "rewrite_query", "refuse"])
    graph.add_edge("rewrite_query", "retrieve")
    graph.add_edge("generate", "verify_answer")
    graph.add_conditional_edges("verify_answer", lambda s:
        "human_review" if s.get("claim_decision") and (
            not s["failures"] or s["failures"] ==
            ["the draft decides the claim; clause facts only"]) else
        "refuse" if s["failures"] or s["answer"].get("refused") else END,
        ["refuse", "human_review", END])
    graph.add_edge("human_review", "finish")
    graph.add_edge("finish", END)
    graph.add_edge("refuse", END)
    return graph.compile(checkpointer=checkpointer)
# endregion

def open_graph():
    from langgraph.checkpoint.sqlite import SqliteSaver
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    return make_graph(SqliteSaver(connection)), connection

