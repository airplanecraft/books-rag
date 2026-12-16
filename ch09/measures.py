"""The measures and the failure classifier for chapter 9.
Book: Chapter 9, section 9.3
Run: python3 ch09/score_retrieval.py
"""
from gold_data import expected, in_pool, triple
CLASSES = ("bad chunking", "filter error", "wrong version",
           "ranked too low", "not recalled")

# region: measures
def score(questions: list[dict], runs: list[list]) -> dict:
    """The headline measures over the 50 scored questions. Recall is
    strict: every expected clause must be in the top-k."""
    found5 = found10 = clauses_found = clauses_total = 0
    reciprocal = 0.0
    version_right = clause_right = clause_entries = supporting = 0
    for question, hits in zip(questions, runs):
        want = expected(question)
        top5 = [triple(m) for _, m in hits[:5]]
        top10 = [triple(m) for _, m in hits]
        found5 += want <= set(top5)
        found10 += want <= set(top10)
        clauses_found += len(want & set(top5))
        clauses_total += len(want)
        ranks = [i + 1 for i, item in enumerate(top10) if item in want]
        reciprocal += 1 / ranks[0] if ranks else 0.0
        for _, metadata in hits[:5]:
            if "clause_id" not in metadata:
                supporting += 1
                continue
            clause_entries += 1
            version_right += (metadata["product"] == question["product"]
                              and metadata["version"]
                              == question["expected_versions"][0])
            clause_right += (metadata["clause_id"]
                             in question["expected_clause_ids"])
    total = len(questions)
    return {"recall5": found5, "recall10": found10, "total": total,
            "clauses": (clauses_found, clauses_total),
            "mrr": reciprocal / total,
            "version": (version_right, clause_entries),
            "clause": (clause_right, clause_entries),
            "supporting": supporting}
# endregion

# region: classify
def classify(question: dict, hits: list, filtered: bool,
             chunks: list[dict]) -> tuple[str, tuple, int | None] | None:
    """One failure class per missed question, by fixed precedence,
    applied to the first missing expected clause."""
    want = sorted(expected(question))
    top5 = [triple(m) for _, m in hits[:5]]
    top10 = [triple(m) for _, m in hits]
    missing = [item for item in want if item not in top5]
    if not missing:
        return None
    target = missing[0]
    rank_of = top10.index(target) + 1 if target in top10 else None
    present = {triple(c["metadata"]) for c in chunks}
    if target not in present:
        return "bad chunking", target, rank_of
    if filtered:
        pool = {triple(c["metadata"]) for c in chunks
                if in_pool(c["metadata"], question["product"],
                           question["expected_versions"][0])}
        leaked = any(item is not None and item[:2] != target[:2]
                     for item in top5)
        if target not in pool or leaked:
            return "filter error", target, rank_of
    if any(item is not None and item[2] == target[2] for item in top5):
        return "wrong version", target, rank_of
    if rank_of is not None:
        return "ranked too low", target, rank_of
    return "not recalled", target, rank_of
# endregion

