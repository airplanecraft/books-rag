"""Re-order the hybrid top-10 with a cross-encoder, measured.
Book: Chapter 11, section 11.5
Run: python3 ch11/rerank.py
"""
from __future__ import annotations
import json, os, statistics, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from data import expected, failures, triple
from hybrid_search import candidates
from measures import categories, scorecard
from rerank_model import CACHE, build_cache
RECORDING = (Path(__file__).parent.parent
             / "recordings/ch11-rerank.txt")

def reorder(chunks: list[dict],
            scores: list[float]) -> list[dict]:
    """Model-score order; ties keep the hybrid order."""
    order = sorted(range(len(chunks)), key=lambda i: (-scores[i], i))
    return [chunks[i] for i in order]

# region: check
def machine_check(questions: list[dict],
                  runs: list[list[dict]]) -> int:
    """Count top-5 clause entries from the wrong product or
    version. Filtered, anything above zero is a bug. This check
    runs after ranking, whichever model produced the order."""
    violations = 0
    for question, hits in zip(questions, runs):
        for chunk in hits[:5]:
            metadata = chunk["metadata"]
            if "clause_id" in metadata and (
                    metadata["product"] != question["product"]
                    or metadata["version"]
                    != question["expected_versions"][0]):
                violations += 1
    return violations

def rerank_node(state: dict, scores: list[float]) -> dict:
    """Chapter 8's graph shape: documents in, top-5 out. The
    node only re-orders; the filter already ran before it."""
    return {"documents": reorder(state["documents"], scores)[:5]}
# endregion

def found(questions: list[dict], runs: list[list[dict]],
          k: int, strict: bool) -> int:
    """Expected clauses (or strict questions) inside the top-k."""
    total = 0
    for question, hits in zip(questions, runs):
        inside = {triple(c["metadata"]) for c in hits[:k]}
        total += (expected(question) <= inside if strict
                  else len(expected(question) & inside))
    return total

def demo() -> str:
    questions, runs, contrast = candidates()
    cache = (json.loads(CACHE.read_text(encoding="utf-8"))
             if CACHE.exists() else build_cache())
    reranked = [reorder(hits[:10],
                        cache["questions"][q["id"]]["scores"])
                for q, hits in zip(questions, runs["hybrid"])]
    columns = {"dense": runs["dense"], "hybrid": runs["hybrid"],
               "hybrid+rerank": reranked}
    seconds = [cache["questions"][q["id"]]["seconds"]
               for q in questions]
    probe = cache["probe_seconds_top10"]
    lines = [
        f"Reranker: {cache['model']}, CPU, {cache['dtype']}",
        f"Latency probe, top-10 pairs: BF16 {probe['bf16']:.2f} s,"
        f" fp32 {probe['fp32']:.2f} s",
        f"50 questions reranked: median "
        f"{statistics.median(seconds):.2f} s per question "
        f"(range {min(seconds):.2f} to {max(seconds):.2f} s)", ""]
    lines += scorecard(questions, columns)
    lines += [""] + categories(questions, columns)
    lines += [
        "", "Stage funnel, expected clauses of 57: "
        f"pool {found(questions, runs['hybrid'], 99, False)}, "
        f"hybrid top-10 {found(questions, runs['hybrid'], 10, False)},"
        f" reranked top-5 {found(questions, reranked, 5, False)}",
        "Strict questions of 50: "
        f"hybrid top-10 {found(questions, runs['hybrid'], 10, True)},"
        f" reranked top-5 {found(questions, reranked, 5, True)}",
        "Version machine check, wrong entries in top-5: "
        f"hybrid {machine_check(questions, runs['hybrid'])}, "
        f"reranked {machine_check(questions, reranked)}",
        "", "Reranked failures, named:"]
    lines += failures(questions, reranked) or ["  none"]
    top5 = reorder(contrast, cache["contrast"]["scores"])[:5]
    wrong = sum(1 for c in top5
                if c["metadata"].get("version") != "2022"
                or c["metadata"]["product"] != "family-health")
    shown = [f"{c['metadata'].get('clause_id') or c['metadata']['doc_id']}"
             f" {c['metadata']['product']} "
             f"{c['metadata'].get('version', 'supporting')}"
             for c in top5]
    lines += ["", "Unfiltered contrast, G001 (2022 waiting period),"
              " dense top-10 reranked:",
              f"  wrong product or version in top-5: {wrong} of 5",
              f"  top-5: {', '.join(shown[:3])},",
              f"         {', '.join(shown[3:])}"]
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
