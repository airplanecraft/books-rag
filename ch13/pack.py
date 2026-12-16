"""Version-filtered dense ranking and the endorsement overlay.
Book: Chapter 13, section 13.3
Run: python3 ch13/update_index.py
"""
from __future__ import annotations
import json, math, textwrap
from pathlib import Path

ROOT = Path(__file__).parent.parent
MIN_SCORE = 0.55  # chapter 8's evidence threshold, unchanged

def question_vectors() -> dict:
    """Chapter 9's cached gold question vectors. Probes and scoring
    embed nothing live."""
    cache = json.loads((ROOT / "ch09" / "query-vectors.json")
                       .read_text(encoding="utf-8"))
    return {q["id"]: q["vector"] for q in cache["questions"]}

def in_pool(metadata: dict, product: str, version: str) -> bool:
    """Chapter 6's filter as a pool test. Status is never tested:
    superseded wording still answers for its own policies."""
    if metadata["product"] != product:
        return False
    return (metadata.get("version") == version
            or version in metadata.get("applies_to_versions", []))

def rank(vector: list[float], points: list[dict], product: str,
         version: str, k: int = 10) -> list[tuple[float, dict]]:
    """Dense cosine ranking inside the pool: chapter 7's main-line
    retriever, unchanged (hybrid and reranking stayed optional in
    chapter 11). Ties break on the key, so runs reproduce."""
    length = math.sqrt(sum(v * v for v in vector))
    scored = []
    for point in points:
        metadata = point["metadata"]
        if not in_pool(metadata, product, version):
            continue
        other = point["vector"]
        score = (sum(a * b for a, b in zip(vector, other)) / length
                 / math.sqrt(sum(b * b for b in other)))
        name = metadata.get("clause_id") or metadata["doc_id"]
        scored.append((-score, metadata["product"],
                       metadata.get("version", ""), name, point))
    scored.sort(key=lambda item: item[:4])
    return [(-item[0], item[4]) for item in scored[:k]]

# region: overlay
def admitted(metadata: dict, rider_purchased: bool | None) -> str:
    """Chapter 8 admitted wording only. The pack now also admits
    an endorsement that applies to the version, with one condition:
    a purchased rider enters only when the schedule shows it.
    Brochure and FAQ stay out; Clause 9.2 ranks them below."""
    if metadata["authority"] == "policy":
        return ""
    if metadata["authority"] != "endorsement":
        return f"{metadata['doc_id']} ({metadata['authority']})"
    if metadata.get("requires_purchase") and rider_purchased is not True:
        return f"{metadata['doc_id']} (rider not shown on schedule)"
    return ""
# endregion

def assemble_pack(points: list[dict], vector: list[float], product: str,
                  version: str,
                  rider_purchased: bool | None = None) -> tuple:
    """Filter, rank, admit. Returns the pack, the kept-out names,
    and a refusal reason when the pack cannot support an answer."""
    ranked = rank(vector, points, product, version, k=8)
    pack, kept_out = [], []
    for score, point in ranked:
        metadata = point["metadata"]
        reason = admitted(metadata, rider_purchased)
        if reason:
            kept_out.append(reason)
        elif len(pack) < 5:
            pack.append({
                "label": f"E{len(pack) + 1}", "product": product,
                "version": metadata.get("version", version),
                "clause_id": metadata.get("clause_id")
                or metadata["doc_id"],
                "page": metadata.get("page_start"),
                "authority": metadata["authority"],
                "status": metadata["status"], "score": score,
                "text": point["text"]})
    if not ranked:
        return [], kept_out, f"no {product} {version} points are held"
    if not pack:
        return [], kept_out, (f"no {product} {version} wording is held; "
                              "only supporting documents apply")
    if pack[0]["score"] < MIN_SCORE:
        return [], kept_out, (f"the closest clause scored "
                              f"{pack[0]['score']:.3f}, below the "
                              f"{MIN_SCORE} threshold for evidence")
    return pack, kept_out, ""

def citation(item: dict) -> str:
    """One citation as product, version, clause, page: the form the
    audit log records for every served answer."""
    page = f" p.{item['page']}" if item["page"] else ""
    return (f"{item['product']} {item['version']} "
            f"{item['clause_id']}{page} ({item['authority']})")

def probe(points: list[dict], vectors: dict, question_id: str,
          version: str, rider: bool | None = None) -> tuple:
    """One fixed gold probe against one index version."""
    return assemble_pack(points, vectors[question_id],
                         "family-health", version, rider)

def describe(label: str, result: tuple) -> str:
    pack, kept_out, reason = result
    if reason:
        return textwrap.fill(f"{label}: refused ({reason})", width=80,
                             subsequent_indent="  ", break_on_hyphens=False)
    top = pack[0]
    return textwrap.fill(
        f"{label}: top {citation(top)} score {top['score']:.3f}, "
        f"status {top['status']}", width=80, subsequent_indent="  ", break_on_hyphens=False)
