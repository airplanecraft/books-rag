"""Evidence packs and grading for the assembled desk.
Book: Chapter 15, section 15.2
Run: python3 ch15/claims_desk.py
"""
from __future__ import annotations
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from desk_guards import instruction_scan
from desk_retrieval import MIN_SCORE, chunks, rank_pool
from desk_switches import DeskConfig, fuse, keyword_rank, rerank

def side_pack(query: list[float], question: str, session: dict,
              product: str, version: str, config: DeskConfig,
              top: int = 5, source: str = "") -> tuple[list, list]:
    """Rank inside one product and version, admit wording only.
    Supporting documents and order-giving text are returned as kept
    out, by name. The switches reorder inside the pool; they never
    widen it. Items carry pointers, scores, and text for drafting;
    text is stripped before the state is checkpointed."""
    ranked = rank_pool(query, session, product, version, k=10)
    ordered = [chunk for _, chunk in ranked]
    scores = {id(chunk): score for score, chunk in ranked}
    if config.use_hybrid:
        ordered = fuse(ordered,
                       keyword_rank(question, ordered, len(chunks())))
    if config.use_rerank:
        ordered = rerank(question, ordered[:10])
    pack, kept_out = [], []
    for chunk in ordered:
        meta = chunk["metadata"]
        name = meta.get("doc_id") or f"clause {meta.get('clause_id')}"
        if meta["authority"] != "policy":
            kept_out.append(f"{name} ({meta['authority']})")
        elif instruction_scan(chunk["text"]):
            kept_out.append(f"{name} (order-giving text, quarantined)")
        elif len(pack) < top:
            pack.append({"product": product, "version": version,
                         "clause_id": meta["clause_id"],
                         "page": meta["page_start"],
                         "authority": "policy",
                         "score": scores[id(chunk)],
                         "source": source, "text": chunk["text"]})
    return pack, kept_out

def merge_packs(packs: list[list[dict]], cap: int = 8) -> list[dict]:
    """Chapter 12's merge: duplicates keep the first copy, labels
    are reassigned, every item keeps its version and source."""
    merged, seen = [], set()
    for pack in packs:
        for item in pack:
            key = (item["version"], item["clause_id"])
            if key not in seen and len(merged) < cap:
                seen.add(key)
                merged.append({**item, "label": f"E{len(merged) + 1}"})
    return merged

def grade_retrieval(pack: list[dict], versions: list[str]) -> list[str]:
    """Chapter 12's deterministic grade; empty means pass. The pack
    must clear the threshold, hold only requested versions, and, for
    compare, hold both sides with each side clearing."""
    if not pack:
        return ["the evidence pack is empty"]
    failures = []
    if len(versions) == 1 and pack[0]["score"] < MIN_SCORE:
        failures.append(f"the closest clause scored {pack[0]['score']:.3f}, "
                        f"below the {MIN_SCORE} threshold for evidence")
    wrong = sorted({item["version"] for item in pack} - set(versions))
    if wrong:
        failures.append("the pack holds unrequested version(s): "
                        + ", ".join(wrong))
    for version in versions:
        side = [item for item in pack if item["version"] == version]
        if not side:
            failures.append(f"no clause from version {version} is in the pack")
        elif len(versions) > 1 and \
                max(item["score"] for item in side) < MIN_SCORE:
            best = max(item["score"] for item in side)
            failures.append(f"version {version} tops out at {best:.3f}, "
                            f"below the {MIN_SCORE} threshold")
    return failures

def clause_text(product: str, version: str, clause_id: str) -> str:
    """Rehydrate one clause by pointer from the cached corpus."""
    for chunk in chunks():
        meta = chunk["metadata"]
        if (meta["product"], meta.get("version"),
                meta.get("clause_id")) == (product, version, clause_id):
            return chunk["text"]
    return ""
