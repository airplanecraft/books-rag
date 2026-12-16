"""Deterministic stand-ins for Chapter 1: similarity and answer writing.
Book: Chapter 1, section 1.5
Run: python ch01/common.py
"""

# No model downloads in this chapter. Two stand-ins let you see the shape
# of the pipeline before the real models arrive:
#
# - ``overlap_score`` stands in for embedding similarity (Chapter 5). It
#   counts shared words between the question and a clause. Like the real
#   thing, it measures how *similar* two texts are. It knows nothing
#   about which policy version should apply.
# - ``answer_from`` stands in for the chat model. It reads the top clause
#   and reports the waiting period it finds there, with a citation.
#
# Ties in score are broken toward the newest version first. That order
# is chosen here, on purpose, to make the risk visible. It is not a
# claim about what real stores do by default. In a real system the
# order of near-identical versions is arbitrary and can drift with the
# index, so nothing may depend on it. The filter removes the question
# from the sort altogether.

from __future__ import annotations

import re
from dataclasses import dataclass


# region: clause-score
@dataclass(frozen=True)
class Clause:
    product: str
    version: str
    clause_id: str
    page: int
    text: str

    @property
    def citation(self) -> str:
        return f"§{self.clause_id} · {self.version} · p.{self.page}"


def _words(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9]+", text.lower()))


def overlap_score(question: str, clause: Clause) -> int:
    """Stand-in similarity: how many question words appear in the clause."""
    return len(_words(question) & _words(clause.text))
# endregion


# region: retrieve
def retrieve(
    clauses: list[Clause],
    question: str,
    product: str | None = None,
    version: str | None = None,
) -> list[tuple[int, Clause]]:
    """Rank clauses by similarity, filtering by product and version first.

    The filter runs *before* ranking: clauses from another product or
    version never enter the candidate list, so similarity never gets a
    chance to pick the wrong one. An empty list means nothing matched;
    the caller must refuse, not guess.
    """
    pool = [
        clause
        for clause in clauses
        if (product is None or clause.product == product)
        and (version is None or clause.version == version)
    ]
    ranked = sorted(
        ((overlap_score(question, clause), clause) for clause in pool),
        key=lambda pair: (-pair[0], -int(pair[1].version)),
    )
    return ranked
# endregion


# region: answer
def answer_from(clause: Clause) -> str:
    """Stand-in generation: report the waiting period in the top clause."""
    match = re.search(r"first (\d+) days", clause.text)
    if match is None:
        return f"I cannot find a waiting period in {clause.citation}."
    return (
        f"The illness waiting period is {match.group(1)} days "
        f"[{clause.citation}]."
    )


def answer_top(ranked: list[tuple[int, Clause]]) -> str:
    """Answer from the top clause, or refuse when the pool is empty."""
    if not ranked:
        return (
            "I cannot answer: no clause matches the requested "
            "product and version."
        )
    return answer_from(ranked[0][1])
# endregion


if __name__ == "__main__":
    demo_clause = Clause(
        product="family-health",
        version="2023",
        clause_id="3.2",
        page=5,
        text="This illness waiting period applies for the first 60 days.",
    )
    question = "How long is the illness waiting period on my 2023 policy?"
    print(f"score {overlap_score(question, demo_clause)}  {demo_clause.citation}")
    print(answer_from(demo_clause))
