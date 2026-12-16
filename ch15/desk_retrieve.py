"""The retrieve node: compare sides, combine split, retry query.
Book: Chapter 15, section 15.2
Run: python3 ch15/claims_desk.py
"""
from __future__ import annotations
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from desk_guards import guard_subquestion
from desk_model import split_question
from desk_nodes import State, session_of, visited
from desk_pack import clause_text, merge_packs, side_pack
from desk_retrieval import embed_texts

def pointers(pack: list[dict]) -> list[dict]:
    """Strip clause text before state is checkpointed."""
    return [{key: value for key, value in item.items() if key != "text"}
            for item in pack]

def with_text(pack: list[dict]) -> list[dict]:
    return [{**item, "text": clause_text(item["product"], item["version"],
                                         item["clause_id"])}
            for item in pack]

def retrieve(state: State, chat_model, desk_config, embed_fn=embed_texts,
             split_fn=split_question) -> dict:
    """One retrieval attempt inside both filters. Compare ranks each
    version side separately. Combine splits first, then merges. A
    retry retrieves the guarded rewrite. Pools never widen."""
    session, product = session_of(state), state["product"]
    kept_out, update = [], {"visited": visited(state, "retrieve")}
    if state["route"] == "compare":
        vector = embed_fn([state["query"]])[0]
        packs = []
        for version in state["versions"]:
            pack, kept = side_pack(vector, state["query"], session,
                                   product, version, desk_config, top=3,
                                   source=f"version {version} side")
            packs.append(pack); kept_out += kept
        update["evidence"] = pointers(merge_packs(packs, cap=6))
    elif state["retries"] == 0:
        subquestions = split_fn(chat_model, state["question"])
        kept, dropped = [], []
        for sub in subquestions:
            if guard_subquestion(state["question"], sub,
                                 state["versions"][0]):
                dropped.append(sub)
            else:
                kept.append(sub)
        queries = kept or [state["question"]]
        packs = []
        for query, vector in zip(queries, embed_fn(queries)):
            pack, kept_names = side_pack(
                vector, query, session, product, state["versions"][0],
                desk_config, top=3, source=query)
            packs.append(pack); kept_out += kept_names
        update.update({"evidence": pointers(merge_packs(packs, cap=8)),
                       "subquestions": kept, "dropped": dropped})
    else:
        vector = embed_fn([state["query"]])[0]
        pack, kept_out = side_pack(vector, state["query"], session,
                                   product, state["versions"][0],
                                   desk_config, top=5, source="rewritten query")
        update["evidence"] = pointers(merge_packs([pack], cap=5))
    update["kept_out"] = sorted(set(kept_out))
    return update
