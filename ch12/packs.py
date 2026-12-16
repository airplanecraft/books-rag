"""Evidence packs for harder questions: one pool per version, merged.
Book: Chapter 12, section 12.2
Run: python3 ch12/compare_versions.py
"""
from __future__ import annotations
import json, math, os, urllib.error, urllib.request
from pathlib import Path

ROOT = Path(__file__).parent.parent
HOST = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")
EMBED_MODEL = "qwen3-embedding:0.6b"
INSTRUCTION = ("Instruct: Given a question about insurance policy terms, "
               "retrieve the clause that answers it\nQuery: ")
MIN_SCORE = 0.55  # chapter 8's evidence threshold, unchanged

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
    """Chapter 5's cached clause vectors, loaded once."""
    global _cache
    if _cache is None:
        cache = json.loads((ROOT / "ch05" / "embeddings.json").read_text())
        _cache = cache["chunks"]
    return _cache


# region: side-pack
def side_pack(query: list[float], product: str, version: str,
              top: int = 3, source: str = "") -> list[dict]:
    """Rank inside one product and version only. The filter runs
    before ranking, as in chapter 8, and only wording clauses are
    admitted. A compare question calls this once per version, so no
    clause can cross from one side to the other."""
    def cosine(vector: list[float]) -> float:
        dot = sum(a * b for a, b in zip(query, vector))
        size = math.sqrt(sum(a * a for a in query)) * \
            math.sqrt(sum(b * b for b in vector))
        return dot / size
    pool = [chunk for chunk in chunks()
            if chunk["metadata"]["product"] == product
            and chunk["metadata"].get("version") == version
            and chunk["metadata"]["authority"] == "policy"]
    ranked = sorted(pool, key=lambda chunk: cosine(chunk["vector"]),
                    reverse=True)[:top]
    return [{"product": product, "version": version,
             "clause_id": chunk["metadata"]["clause_id"],
             "page": chunk["metadata"]["page_start"],
             "authority": "policy", "score": cosine(chunk["vector"]),
             "source": source, "text": chunk["text"]}
            for chunk in ranked]


def merge_packs(packs: list[list[dict]], cap: int = 8) -> list[dict]:
    """Merge side packs into one evidence pack. Duplicates by
    version and clause keep their first, highest-ranked copy, labels
    are reassigned in merge order, and every item keeps the version
    and the sub-question or side that brought it."""
    merged, seen = [], set()
    for pack in packs:
        for item in pack:
            key = (item["version"], item["clause_id"])
            if key not in seen and len(merged) < cap:
                seen.add(key)
                merged.append({**item, "label": f"E{len(merged) + 1}"})
    return merged
# endregion


# region: grade
def grade_retrieval(pack: list[dict], versions: list[str]) -> list[str]:
    """Grade a pack by deterministic rules; empty means pass. The
    pack must be non-empty, clear the 0.55 threshold, hold only the
    requested versions, and, for a compare question, hold both
    sides with each side clearing the threshold. Whether a
    multi-hop pack is complete cannot be graded here; the gold set
    measures that afterwards."""
    if not pack:
        return ["the evidence pack is empty"]
    failures = []
    if len(versions) == 1 and pack[0]["score"] < MIN_SCORE:
        failures.append(f"the closest clause scored {pack[0]['score']:.3f}, "
                        f"below the {MIN_SCORE} threshold for evidence")
    wrong = sorted({item["version"] for item in pack} - set(versions))
    if wrong:
        failures.append(f"the pack holds unrequested version(s): "
                        f"{', '.join(wrong)}")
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
# endregion
