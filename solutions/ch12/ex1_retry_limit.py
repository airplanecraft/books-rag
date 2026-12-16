"""Exercise 1: lower the retry limit; count what the loop spends.
Book: Chapter 12, section 12.5
Run: python3 solutions/ch12/ex1_retry_limit.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2] / "ch12"))
import harder_graph
from harder_graph import make_graph, run_question

WEAK = [{"label": "E1", "product": "family-health", "version": "2024",
         "clause_id": "3.2", "page": 5, "authority": "policy",
         "score": 0.400, "source": "", "text": "60 days."}]


def run_with_limit(limit: int) -> dict:
    harder_graph.RETRY_LIMIT = limit
    calls = {"count": 0}
    def rewrite(chat, question):
        calls["count"] += 1
        return question + " clause wording" * calls["count"]
    graph = make_graph(
        chat_model=object(), retrieve_fn=lambda state: WEAK,
        rewrite_fn=rewrite,
        draft_fn=lambda *args: {"refused": True, "citations": []})
    return run_question(graph, "My 2024 Family Health policy. Dog bills?")


# The pack never improves, so the limit is the only thing that stops
# the loop: limit 1 spends one rewrite and two retrievals, limit 2
# spends two rewrites and three retrievals. Both refuse.
for limit in (1, 2):
    result = run_with_limit(limit)
    print(f"Retry limit {limit}: rewrites {result['retries']}, "
          f"attempts {len(result['attempts'])}, ending {result['ending']}.")
