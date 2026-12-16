"""Exercise 3: the graph with a stand-in model, answered and asked.
Book: Chapter 8, section 8.3
Run: python3 solutions/ch08/ex3_standin_graph.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2] / "ch08"))
from answer_graph import make_graph, show
from verify_citations import demo_pack

class StandInReply:
    def __init__(self, content: str):
        self.content = content

class StandInChat:
    """A chat model that always drafts the same structured answer,
    so the graph logic can be tested without downloading weights."""
    def invoke(self, messages):
        return StandInReply(
            '{"version": "2024", "answer": "Under the 2024 version, '
            'the illness waiting period is 60 days.", "citations": '
            '[{"product": "family-health", "version": "2024", '
            '"clause_id": "3.2", "page": 5}], "refused": false, '
            '"next_step": "Keep the policy schedule."}')

def stand_in_pack(question: str, product: str, version: str) -> tuple:
    pack = [item for item in demo_pack() if item["authority"] == "policy"]
    for number, item in enumerate(pack, start=1):
        item["label"] = f"E{number}"
        item["score"] = 0.733
    return pack, ["faq-family-health-web (faq)"], ""

graph = make_graph(chat_model=StandInChat(), pack_fn=stand_in_pack)
for question in (
        "My Family Health policy is the 2024 version. "
        "How long is the illness waiting period?",
        "How long is the waiting period on my policy?"):
    result = graph.invoke({"question": question})
    result.setdefault("route", "answered")
    print("\n".join(show(result)))
    print()
