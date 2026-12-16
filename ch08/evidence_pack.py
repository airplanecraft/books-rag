"""Assemble the evidence pack: filter first, rank, admit wording only.
Book: Chapter 8, section 8.2
Run: python3 ch08/answer_graph.py
"""
from __future__ import annotations
import json, math, os, urllib.error, urllib.request
from pathlib import Path

ROOT = Path(__file__).parent.parent
HOST = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")
EMBED_MODEL = "qwen3-embedding:0.6b"
INSTRUCTION = ("Instruct: Given a question about insurance policy terms, "
               "retrieve the clause that answers it\nQuery: ")
MIN_SCORE = 0.55  # chapter 7's score threshold, set from measured scores

def post(path: str, body: dict) -> dict:
    """One JSON call to the local Ollama service."""
    request = urllib.request.Request(
        HOST + path, data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=900) as reply:
            return json.load(reply)
    except urllib.error.URLError as error:
        raise SystemExit(f"Cannot reach Ollama at {HOST} ({error}). "
                         "Start Ollama, then pull the two models.") from error

# region: evidence-pack
def assemble_pack(question: str, product: str, version: str) -> tuple[list, list, str]:
    """Filter first, then rank, then assemble. Chapter 5's cached
    clause vectors are scored against the live question vector, but
    only inside the product and version the question named. The pack
    admits wording clauses only; supporting documents are returned
    as kept out, with the FAQ's stale numbers among them."""
    cache = json.loads((ROOT / "ch05" / "embeddings.json").read_text())
    query = post("/api/embed", {"model": EMBED_MODEL,
                 "input": [INSTRUCTION + question]})["embeddings"][0]
    def cosine(vector: list) -> float:
        dot = sum(a * b for a, b in zip(query, vector))
        size = math.sqrt(sum(a * a for a in query)) * \
            math.sqrt(sum(b * b for b in vector))
        return dot / size
    pool = [chunk for chunk in cache["chunks"]
            if chunk["metadata"]["product"] == product
            and (chunk["metadata"].get("version") == version
                 or version in chunk["metadata"].get("applies_to_versions", []))]
    ranked = sorted(pool, key=lambda chunk: cosine(chunk["vector"]),
                    reverse=True)[:8]
    pack, kept_out = [], []
    for chunk in ranked:
        meta = chunk["metadata"]
        if meta["authority"] != "policy":
            kept_out.append(f"{meta['doc_id']} ({meta['authority']})")
        elif len(pack) < 5:
            pack.append({"label": f"E{len(pack) + 1}", "product": product,
                         "version": version, "clause_id": meta["clause_id"],
                         "page": meta["page_start"], "authority": "policy",
                         "score": cosine(chunk["vector"]),
                         "text": chunk["text"]})
    if not pool:
        return [], kept_out, f"no {product} {version} clauses are held"
    if not pack or pack[0]["score"] < MIN_SCORE:
        best = pack[0]["score"] if pack else 0.0
        return [], kept_out, (f"the closest clause scored {best:.3f}, below "
                              f"the {MIN_SCORE} threshold for evidence")
    return pack, kept_out, ""
# endregion
