"""The two opt-in switches: hybrid fusion and reranking, off.
Book: Chapter 15, section 15.2
Run: python3 ch15/claims_desk.py
"""
from __future__ import annotations
import math, re
from collections import Counter

# region: switches
class DeskConfig:
    """The two measured switches. Chapter 11 found hybrid plus
    rerank slower and no better on the frozen set (recall@5 46 of
    50 against 47, median 13.43 seconds a question), so both
    default to off. Turning one on is a change that must re-run
    acceptance and beat the dense baseline on the desk's own
    frozen set before it ships."""
    def __init__(self, use_hybrid: bool = False,
                 use_rerank: bool = False) -> None:
        self.use_hybrid = use_hybrid
        self.use_rerank = use_rerank
# endregion

TOKEN = re.compile(r"[a-z]+|\d+(?:\.\d+)?")

def keyword_rank(question: str, pool: list[dict],
                 corpus_size: int) -> list[dict]:
    """BM25 over the pool, chapter 11's settings: k1 1.5, b 0.75."""
    words = [Counter(TOKEN.findall(c["text"].lower())) for c in pool]
    lengths = [sum(w.values()) for w in words]
    average = sum(lengths) / max(len(pool), 1)
    seen = Counter()
    for counter in words:
        seen.update(counter.keys())
    rarity = {word: math.log(1 + (corpus_size - count + 0.5)
                             / (count + 0.5))
              for word, count in seen.items()}
    wanted = set(TOKEN.findall(question.lower()))
    scored = []
    for index, chunk in enumerate(pool):
        score = 0.0
        for word in wanted:
            count = words[index].get(word, 0)
            if count:
                score += rarity.get(word, 0.0) * count * 2.5 / (
                    count + 1.5 * (0.25 + 0.75 * lengths[index] / average))
        scored.append((-score, index, chunk))
    scored.sort(key=lambda item: item[:2])
    return [item[2] for item in scored]

def fuse(first: list[dict], second: list[dict]) -> list[dict]:
    """Reciprocal rank fusion, chapter 11: each list votes
    1 / (60 + rank). Raw scores are never added."""
    votes, by_id = {}, {}
    for ranking in (first, second):
        for rank, chunk in enumerate(ranking, start=1):
            votes[id(chunk)] = votes.get(id(chunk), 0.0) + 1 / (60 + rank)
            by_id[id(chunk)] = chunk
    return sorted(by_id.values(), key=lambda c: -votes[id(c)])

def rerank(question: str, candidates: list[dict]) -> list[dict]:
    """Opt-in cross-encoder reorder, chapter 11's model. Lazy: the
    default desk never imports or downloads it. The version and
    permission filters have already run; this only reorders."""
    from sentence_transformers import CrossEncoder
    model = CrossEncoder("Qwen/Qwen3-Reranker-0.6B",
                         trust_remote_code=True)
    scores = model.predict([(question, c["text"]) for c in candidates])
    order = sorted(range(len(candidates)), key=lambda i: -scores[i])
    return [candidates[i] for i in order]
