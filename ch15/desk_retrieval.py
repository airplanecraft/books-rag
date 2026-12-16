"""Retrieval for the assembled desk: both filters, then ranking.
Book: Chapter 15, section 15.2
Run: python3 ch15/claims_desk.py
"""
from __future__ import annotations
import json, math, os, sys, urllib.error, urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

ROOT = Path(__file__).parent.parent
HOST = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")
EMBED_MODEL = "qwen3-embedding:0.6b"
INSTRUCTION = ("Instruct: Given a question about insurance policy terms, "
               "retrieve the clause that answers it\nQuery: ")
MIN_SCORE = 0.55  # chapter 8's threshold, unchanged since chapter 7
_cache = None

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

def embed_texts(texts: list[str]) -> list[list[float]]:
    """Embed questions live, with chapter 5's instruction prefix."""
    body = {"model": EMBED_MODEL,
            "input": [INSTRUCTION + text for text in texts]}
    return post("/api/embed", body)["embeddings"]

def chunks() -> list[dict]:
    """Chapter 5's cached clause vectors, loaded once, as data."""
    global _cache
    if _cache is None:
        cache = json.loads((ROOT / "ch05" / "embeddings.json").read_text())
        _cache = cache["chunks"]
    return _cache

def allowed_roles(metadata: dict) -> list[str]:
    """Chapter 14's policy: corpus documents admit all three roles;
    a bought endorsement is gated by requires_purchase instead."""
    return metadata.get("allowed_roles",
                        ["customer", "agent", "underwriter"])

# region: pool
def in_pool(metadata: dict, session: dict, product: str,
            version: str) -> bool:
    """Both filters in one pool test, before ranking. Permission:
    the session role is admitted, a customer stays in one product
    line, and a purchase-gated document needs the entitlement.
    Version: the clause version matches, or a supporting document
    lists the version as applicable. Role and entitlement are
    session facts, never read from the question text."""
    if session["role"] not in allowed_roles(metadata):
        return False
    if session.get("product_line") and \
            metadata["product"] != session["product_line"]:
        return False
    if metadata.get("requires_purchase") and not session.get("rider"):
        return False
    if metadata["product"] != product:
        return False
    return (metadata.get("version") == version
            or version in metadata.get("applies_to_versions", []))
# endregion

def cosine(query: list[float], vector: list[float]) -> float:
    dot = sum(a * b for a, b in zip(query, vector))
    size = math.sqrt(sum(a * a for a in query)) * \
        math.sqrt(sum(b * b for b in vector))
    return dot / size

def rank_pool(query: list[float], session: dict, product: str,
              version: str, k: int = 10) -> list[tuple[float, dict]]:
    """Dense ranking inside the pool. Nothing outside the pool is
    scored, shown, or sent to a model."""
    scored = [(cosine(query, chunk["vector"]), chunk)
              for chunk in chunks()
              if in_pool(chunk["metadata"], session, product, version)]
    scored.sort(key=lambda item: -item[0])
    return scored[:k]
