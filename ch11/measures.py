"""Chapter 9's measures and the printed scorecard tables.
Book: Chapter 11, section 11.4
Run: python3 ch11/hybrid_search.py
"""
from data import MAIN, expected, percent, triple

# region: measures
def score(questions: list[dict], runs: list[list[dict]]) -> dict:
    """Chapter 9's measures, unchanged. Each run is a ranked list
    of chunks; recall and version accuracy read the top-5, MRR
    reads the top-10 window every column shares."""
    found5 = clauses_found = clauses_total = 0
    reciprocal = 0.0
    version_right = clause_entries = supporting = 0
    for question, hits in zip(questions, runs):
        want = expected(question)
        top5 = [triple(c["metadata"]) for c in hits[:5]]
        top10 = [triple(c["metadata"]) for c in hits[:10]]
        found5 += want <= set(top5)
        clauses_found += len(want & set(top5))
        clauses_total += len(want)
        ranks = [i + 1 for i, item in enumerate(top10)
                 if item in want]
        reciprocal += 1 / ranks[0] if ranks else 0.0
        for chunk in hits[:5]:
            metadata = chunk["metadata"]
            if "clause_id" not in metadata:
                supporting += 1
                continue
            clause_entries += 1
            version_right += (
                metadata["product"] == question["product"]
                and metadata["version"]
                == question["expected_versions"][0])
    return {"recall5": found5, "total": len(questions),
            "clauses": (clauses_found, clauses_total),
            "mrr": reciprocal / len(questions),
            "version": (version_right, clause_entries),
            "supporting": supporting}
# endregion


def scorecard(questions: list[dict],
              runs: dict[str, list[list[dict]]]) -> list[str]:
    """The headline table, one column per system, chapter 9 rows."""
    scores = {name: score(questions, run)
              for name, run in runs.items()}
    head = "".join(f"{name:>16}" for name in runs)
    lines = ["Main scorecard, 50 single-version questions",
             f"{'measure':<28}{head}"]
    rows = [("recall@5 (strict)",
             lambda s: percent(s["recall5"], s["total"])),
            ("clause recall@5", lambda s: percent(*s["clauses"])),
            ("MRR (top-10)", lambda s: f"{s['mrr']:.3f}"),
            ("version accuracy (top-5)",
             lambda s: percent(*s["version"])),
            ("supporting docs in top-5",
             lambda s: f"{s['supporting']} entries")]
    for label, show in rows:
        cells = "".join(f"{show(scores[name]):>16}" for name in runs)
        lines.append(f"{label:<28}{cells}")
    return lines

def categories(questions: list[dict],
               runs: dict[str, list[list[dict]]]) -> list[str]:
    """Strict recall@5 by category, one column per system."""
    head = "".join(f"{name:>16}" for name in runs)
    lines = ["By category (strict recall@5)",
             f"{'category':<24}{'n':>3}{head}"]
    for category in MAIN:
        part = [i for i, q in enumerate(questions)
                if q["category"] == category]
        subset = [questions[i] for i in part]
        cells = ""
        for name in runs:
            found = score(subset, [runs[name][i] for i in part])
            cells += f"{percent(found['recall5'], len(part)):>16}"
        lines.append(f"{category:<24}{len(part):>3}{cells}")
    return lines
