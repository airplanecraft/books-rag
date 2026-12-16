"""Rank clauses against questions, and watch the version trap.
Book: Chapter 5, section 5.3
Run: python3 ch05/nearest_neighbours.py
"""
import os, sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
RECORDING = ROOT / "recordings" / "ch05-nearest-neighbours.txt"
if __name__ == "__main__" and os.environ.get("OFFLINE") == "1":
    print(RECORDING.read_text(encoding="utf-8"), end=""); sys.exit(0)

import json, math, re
sys.path.insert(0, str(Path(__file__).parent))
from embed_clauses import CACHE, INSTRUCTION, MODEL, QwenEmbeddings

QUERY_CACHE = Path(__file__).parent / "query-vectors.json"
QUESTIONS = [("en_waiting", "How long is the waiting period before coverage starts?"),
             ("zh_waiting", "等待期是多久？投保后多久开始生效？"),
             ("zh_dental", "牙科治疗保不保？")]


# region: cosine-and-rank
def cosine(left: list[float], right: list[float]) -> float:
    """1.0 means same direction. Length does not count, direction does."""
    dot = sum(a * b for a, b in zip(left, right))
    lengths = (math.sqrt(sum(a * a for a in left))
               * math.sqrt(sum(b * b for b in right)))
    return dot / lengths


def rank(chunks: list[dict], query_vector: list[float]) -> list[tuple]:
    """Every chunk scored against the question, best first. No filter:
    this chapter measures what similarity alone does."""
    scored = [(cosine(query_vector, chunk["vector"]), chunk)
              for chunk in chunks]
    return sorted(scored, key=lambda pair: -pair[0])
# endregion


def load_cache() -> dict:
    if not CACHE.exists():
        raise SystemExit("No ch05/embeddings.json yet. Run embed_clauses.py first.")
    return json.loads(CACHE.read_text(encoding="utf-8"))


def label(chunk: dict) -> str:
    meta = chunk["metadata"]
    clause = meta.get("clause_id") or meta.get("doc_id")
    return f"{meta['product']:<14} {meta.get('version') or '-':<5} {clause:<6}"


def top_lines(ranked: list[tuple], count: int) -> list[str]:
    return [f"  {place}  {label(chunk)} {score:.4f}  "
            f"{chunk['metadata'].get('heading', 'supporting document')}"
            for place, (score, chunk) in enumerate(ranked[:count], start=1)]


def demo() -> str:
    cache = load_cache(); chunks = cache["chunks"]
    embedder = QwenEmbeddings()
    vectors = {name: embedder.embed_query(q) for name, q in QUESTIONS}
    ranked_by_name = {name: rank(chunks, v) for name, v in vectors.items()}
    # The same English question with no instruction prefix, for comparison.
    plain = embedder._embed([QUESTIONS[0][1]])[0]
    vectors["en_waiting_no_prefix"] = plain
    ranked_plain = rank(chunks, plain)
    QUERY_CACHE.write_text(json.dumps(
        {"model": MODEL, "instruction": INSTRUCTION,
         "queries": [{"name": name, "text": dict(QUESTIONS).get(
             name, QUESTIONS[0][1] + " (no instruction prefix)"),
             "vector": [round(v, 6) for v in vector]}
            for name, vector in vectors.items()]},
        ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    lines = [f"Ranking {len(chunks)} chunks by cosine similarity alone.",
             "No product filter. No version filter. That is the point.", "",
             f"Q (English): {QUESTIONS[0][1]}"]
    lines += top_lines(ranked_by_name["en_waiting"], 5)
    versions = [(score, chunk) for score, chunk
                in ranked_by_name["en_waiting"]
                if chunk["metadata"].get("clause_id") == "3.2"
                and chunk["metadata"]["product"] == "family-health"]
    places = {id(chunk): place for place, (_, chunk)
              in enumerate(ranked_by_name["en_waiting"], start=1)}
    lines += ["", "The same clause in five versions, same question:",
              "  version  waiting period  score   rank of 132"]
    for score, chunk in sorted(versions,
                               key=lambda p: p[1]["metadata"]["version"]):
        days = re.search(r"first (\d+) days", chunk["text"]).group(1)
        lines.append(f"  {chunk['metadata']['version']}     {days:>3} days"
                     f"       {score:.4f}  {places[id(chunk)]}")
    scores = [score for score, _ in versions]
    best_other = next(score for score, chunk
                      in ranked_by_name["en_waiting"]
                      if chunk["metadata"].get("clause_id") != "3.2")
    lines += [f"Spread across the five versions: "
              f"{max(scores) - min(scores):.4f}",
              f"Best different clause scores {best_other:.4f}.",
              "Similarity found the clause. It cannot pick the version.",
              "", f"Q (Chinese): {QUESTIONS[1][1]}"]
    lines += top_lines(ranked_by_name["zh_waiting"], 5)
    lines += ["", f"Q (Chinese): {QUESTIONS[2][1]}"]
    lines += top_lines(ranked_by_name["zh_dental"], 3)
    lines += ["", "Same English question, no instruction prefix:"]
    lines += top_lines(ranked_plain, 3)
    with_top = ranked_by_name["en_waiting"][0][0]
    lines += [f"Top score with prefix {with_top:.4f}, "
              f"without {ranked_plain[0][0]:.4f}.",
              "Query vectors saved to ch05/query-vectors.json "
              "for offline replay."]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    output = demo(); print(output, end="")
    if "--record" in sys.argv:
        RECORDING.write_text(output, encoding="utf-8")
        print(f"[recorded to {RECORDING.name}]")
