"""Score retrieval on the frozen gold set: the first scorecard.
Book: Chapter 9, section 9.5
Run: python3 ch09/score_retrieval.py
"""
from __future__ import annotations
import os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from gold_data import MAIN, load, rank, triple
from measures import CLASSES, classify, score
RECORDING = Path(__file__).parent.parent / "recordings/ch09-score-retrieval.txt"

def percent(part: int, whole: int) -> str:
    return f"{part}/{whole} ({100 * part / whole:.0f}%)"

def demo() -> str:
    questions, chunks, vectors = load()
    main = [q for q in questions if q["category"] in MAIN]
    runs = {name: [] for name in ("plain", "filtered")}
    for question in main:
        vector = vectors[question["id"]]
        runs["plain"].append(rank(vector, chunks))
        runs["filtered"].append(rank(vector, chunks, question["product"],
                                     question["expected_versions"][0]))
    scores = {name: score(main, run) for name, run in runs.items()}
    lines = [
        "Gold set gold-v1: 72 questions, 50 scored for retrieval",
        "(10 compare, 6 clarify, 6 refuse are diagnostics below)",
        f"Chunks: {len(chunks)} (128 clauses + 4 supporting documents)",
        "Question vectors: ch09/query-vectors.json (cached, no model)",
        "", "Main scorecard, 50 single-version questions",
        f"{'measure':<28} {'no filter':>18} {'version filter':>18}"]
    rows = [
        ("recall@5 (strict)", lambda s: percent(s["recall5"], s["total"])),
        ("recall@10 (strict)", lambda s: percent(s["recall10"], s["total"])),
        ("clause recall@5", lambda s: percent(*s["clauses"])),
        ("MRR (top-10)", lambda s: f"{s['mrr']:.3f}"),
        ("version accuracy (top-5)", lambda s: percent(*s["version"])),
        ("clause accuracy (top-5)", lambda s: percent(*s["clause"])),
        ("supporting docs in top-5",
         lambda s: f"{s['supporting']} entries")]
    for label, show in rows:
        lines.append(f"{label:<28} {show(scores['plain']):>18} "
                     f"{show(scores['filtered']):>18}")
    lines += ["", "By category (strict recall@5, MRR filtered)",
              f"{'category':<24} {'n':>3} {'no filter':>12} "
              f"{'filtered':>12} {'MRR filt.':>10}"]
    for category in MAIN:
        subset = [i for i, q in enumerate(main) if q["category"] == category]
        part = [main[i] for i in subset]
        plain = score(part, [runs["plain"][i] for i in subset])
        filt = score(part, [runs["filtered"][i] for i in subset])
        lines.append(f"{category:<24} {len(part):>3} "
                     f"{percent(plain['recall5'], len(part)):>12} "
                     f"{percent(filt['recall5'], len(part)):>12} "
                     f"{filt['mrr']:>10.3f}")
    top_scores = [hits[0][0] for hits in runs["filtered"]]
    lines += ["", f"Chapter 8 gate: filtered top-1 score >= 0.55 for "
              f"{sum(s >= 0.55 for s in top_scores)}/50 questions; "
              f"lowest top-1 {min(top_scores):.3f}"]
    compare = [q for q in questions if q["category"] == "cross_version_compare"]
    both = sides = 0
    for question in compare:
        found = []
        for version in question["expected_versions"]:
            hits = rank(vectors[question["id"]], chunks,
                        question["product"], version, k=5)
            want = (question["product"], version,
                    question["expected_clause_ids"][0])
            found.append(want in [triple(m) for _, m in hits])
        both += all(found)
        sides += sum(found)
    clarify = [q for q in questions if q["category"] == "version_unknown_clarify"]
    related = first = 0
    for question in clarify:
        hits = rank(vectors[question["id"]], chunks, k=5)
        clause_ids = [m.get("clause_id") for _, m in hits]
        related += question["expected_clause_ids"][0] in clause_ids
        first += clause_ids[0] == question["expected_clause_ids"][0]
    refuse = [q for q in questions if q["category"] == "no_answer_refuse"]
    refuse_top = [rank(vectors[q["id"]], chunks, k=1)[0][0] for q in refuse]
    lines += ["", "Diagnostics, outside the headline denominators",
              f"compare (10): two filtered runs, both clauses found "
              f"{both}/10, sides found {sides}/20",
              f"clarify (6): related clause in unfiltered top-5 "
              f"{related}/6, at rank 1 {first}/6",
              f"refuse (6): unfiltered top-1 scores "
              f"{min(refuse_top):.3f} to {max(refuse_top):.3f}; "
              f"below the 0.55 gate {sum(s < 0.55 for s in refuse_top)}/6"]
    failures = {}
    for name, filtered in (("plain", False), ("filtered", True)):
        found = [classify(q, hits, filtered, chunks)
                 for q, hits in zip(main, runs[name])]
        failures[name] = [(q, f) for q, f in zip(main, found) if f]
    lines += ["", "Failure classes, strict recall@5 misses",
              f"{'class':<16} {'no filter':>14} {'version filter':>16}"]
    for name in CLASSES:
        counts = [sum(1 for _, f in failures[key] if f[0] == name)
                  for key in ("plain", "filtered")]
        lines.append(f"{name:<16} {counts[0]:>4} of "
                     f"{len(failures['plain']):<9} {counts[1]:>4} of "
                     f"{len(failures['filtered'])}")
    lines.append("Filtered failures, named:")
    if not failures["filtered"]: lines.append("  none")
    for question, (name, target, rank_of) in failures["filtered"]:
        where = f"rank {rank_of}" if rank_of else "absent from top-10"
        lines.append(f"  {question['id']} {name}, missing clause "
                     f"{target[2]} ({where})")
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
