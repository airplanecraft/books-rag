"""Wire the harder-questions graph: routes and the retry loop.
Book: Chapter 12, section 12.5
Run: python3 ch12/rewrite_retry.py
"""
from __future__ import annotations
import sys
from functools import partial
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from model_calls import QwenChat, draft_answer, rewrite_query, split_question
from nodes import (RETRY_LIMIT, State, clarify, generate, grade,
                   parse_route, refuse, retrieve, rewrite, verify)
from packs import embed_texts

# region: retry-graph
def make_graph(chat_model=None, embed_fn=embed_texts, split_fn=split_question,
               rewrite_fn=rewrite_query, draft_fn=draft_answer,
               retrieve_fn=None):
    """Wire the routes and the retry loop. A weak grade rewrites
    and retrieves again, at most twice; then the run refuses."""
    from langgraph.graph import END, START, StateGraph
    chat = chat_model or QwenChat()
    graph = StateGraph(State)
    graph.add_node("parse_route", parse_route)
    graph.add_node("clarify", clarify)
    graph.add_node("retrieve", partial(
        retrieve, chat_model=chat, embed_fn=embed_fn, split_fn=split_fn,
        retrieve_fn=retrieve_fn))
    graph.add_node("grade_retrieval", grade)
    graph.add_node("rewrite_query", partial(
        rewrite, chat_model=chat, rewrite_fn=rewrite_fn))
    graph.add_node("generate", partial(
        generate, chat_model=chat, draft_fn=draft_fn))
    graph.add_node("verify_answer", verify)
    graph.add_node("refuse", refuse)
    graph.add_edge(START, "parse_route")
    graph.add_conditional_edges("parse_route", lambda s:
        "clarify" if s["route"] == "clarify" else "retrieve",
        ["clarify", "retrieve"])
    graph.add_edge("retrieve", "grade_retrieval")
    graph.add_conditional_edges(
        "grade_retrieval",
        lambda s: "generate" if not s["grade_failures"] else
        "rewrite_query" if s["retries"] < RETRY_LIMIT else "refuse",
        ["generate", "rewrite_query", "refuse"])
    graph.add_edge("rewrite_query", "retrieve")
    graph.add_edge("generate", "verify_answer")
    graph.add_conditional_edges("verify_answer", lambda s:
        "refuse" if s["failures"] or s["answer"].get("refused") else END,
        ["refuse", END])
    graph.add_edge("clarify", END)
    graph.add_edge("refuse", END)
    return graph.compile()
# endregion


def run_question(graph, question: str, product: str = "family-health") -> dict:
    result = graph.invoke({"question": question, "product": product})
    result.setdefault("ending", "answered")
    return result


