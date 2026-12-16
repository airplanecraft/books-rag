"""Keyword ranking beside meaning ranking, merged by rank.
Book: Chapter 11, section 11.4
Run: python3 ch11/hybrid_search.py
"""
from __future__ import annotations
import math, os, re, sys
from collections import Counter
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from data import dense_rank, failures, load, pool, tie_break
from measures import categories, scorecard
RECORDING = (Path(__file__).parent.parent
             / "recordings/ch11-hybrid-search.txt")
TOKEN = re.compile(r"[a-z]+|\d+(?:[.,]\d+)*")

def tokens(text: str) -> list[str]:
    """Words, clause numbers, amounts as tokens: 'Clause 4.1'
    gives clause, 4.1; 'USD 200,000' gives usd, 200000."""
    found = TOKEN.findall(text.lower())
    return [tok.replace(",", "") for tok in found]

# region: bm25
class KeywordIndex:
    """BM25 over all 132 chunks; ranking restricted to the pool.
    Word rarity and average length are index statistics."""

    def __init__(self, chunks: list[dict]) -> None:
        self.words = [Counter(tokens(c["text"])) for c in chunks]
        self.lengths = [sum(w.values()) for w in self.words]
        self.average = sum(self.lengths) / len(chunks)
        self.position = {id(c): i for i, c in enumerate(chunks)}
        seen = Counter()
        for words in self.words: seen.update(words.keys())
        total = len(chunks)
        self.rarity = {word: math.log(
            1 + (total - count + 0.5) / (count + 0.5))
            for word, count in seen.items()}

    def rank(self, question: str,
             chunks: list[dict]) -> list[dict]:
        """Best first. Rare words count more, repeats saturate,
        long chunks are discounted: k1 = 1.5, b = 0.75."""
        wanted, scored = set(tokens(question)), []
        for chunk in chunks:
            i = self.position[id(chunk)]
            words, length = self.words[i], self.lengths[i]
            total = 0.0
            for word in wanted:
                count = words.get(word, 0)
                if count:
                    total += self.rarity[word] * count * 2.5 / (
                        count + 1.5 * (0.25 + 0.75 * length
                                       / self.average))
            scored.append((-total,
                           tie_break(chunk["metadata"]), chunk))
        scored.sort(key=lambda item: item[:2])
        return [item[2] for item in scored]
# endregion

# region: fusion
def fuse(first: list[dict], second: list[dict],
         constant: int = 60) -> list[dict]:
    """Reciprocal rank fusion: each list votes 1 / (60 + rank).
    Raw scores are never added; their scales are unrelated."""
    votes: dict[int, float] = {}; chunks: dict[int, dict] = {}
    for ranking in (first, second):
        for rank, chunk in enumerate(ranking, start=1):
            votes[id(chunk)] = (votes.get(id(chunk), 0.0)
                                + 1 / (constant + rank))
            chunks[id(chunk)] = chunk
    return sorted(chunks.values(), key=lambda chunk: (
        -votes[id(chunk)], tie_break(chunk["metadata"])))
# endregion

def rankings() -> tuple[list[dict], dict[str, list[list[dict]]]]:
    """Dense, keyword, hybrid lists, each inside its pool."""
    questions, chunks, vectors = load()
    index = KeywordIndex(chunks)
    runs: dict[str, list[list[dict]]] = {
        "dense": [], "keyword": [], "hybrid": []}
    for question in questions:
        inside = pool(question, chunks)
        dense = dense_rank(vectors[question["id"]], inside)
        keyword = index.rank(question["question_en"], inside)
        runs["dense"].append(dense)
        runs["keyword"].append(keyword)
        runs["hybrid"].append(fuse(dense, keyword))
    return questions, runs

def candidates() -> tuple[list[dict], dict, list[dict]]:
    """Rankings plus G001's unfiltered dense top-10 (11.5)."""
    questions, runs = rankings()
    _, chunks, vectors = load()
    contrast = dense_rank(vectors["G001"], chunks)[:10]
    return questions, runs, contrast

def demo() -> str:
    questions, runs = rankings()
    lines = ["Gold set gold-v1: 50 scored questions, chapter 9 pools",
             "Keyword ranking: BM25 k1=1.5 b=0.75, plain Python",
             "Hybrid: reciprocal rank fusion, constant 60, top-10 kept",
             ""]
    lines += scorecard(questions, runs)
    lines += [""] + categories(
        questions, {"dense": runs["dense"],
                    "hybrid": runs["hybrid"]})
    lines += ["", "Hybrid failures, named:"]
    lines += failures(questions, runs["hybrid"]) or ["  none"]
    return "\n".join(lines) + "\n"

if __name__ == "__main__":
    if os.environ.get("OFFLINE") == "1":
        print(RECORDING.read_text(encoding="utf-8"), end="")
    else:
        output = demo()
        print(output, end="")
        if "--record" in sys.argv:
            RECORDING.parent.mkdir(parents=True, exist_ok=True)
            RECORDING.write_text(output, encoding="utf-8")
            print(f"[recorded to {RECORDING.name}]")
