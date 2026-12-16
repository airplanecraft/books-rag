"""Tests for Chapter 8 code and exercise solutions.
Book: Chapter 8, section 8.6
Run: python3 tests/test_ch08.py
"""

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent


def run(script: str, offline: bool = False) -> str:
    env = {**os.environ, "OFFLINE": "1"} if offline else None
    result = subprocess.run(
        [sys.executable, script], cwd=ROOT, capture_output=True,
        text=True, check=True, env=env)
    return result.stdout


# Offline replay needs no model and must match the recordings byte for byte.
recorded = "".join((ROOT / "recordings" / name).read_text(encoding="utf-8")
                   for name in ("ch08-answer-graph.txt",
                                "ch08-verify-citations.txt"))
assert run("ch08/offline.py") == recorded
for script, name in (("ch08/answer_graph.py", "ch08-answer-graph.txt"),
                     ("ch08/verify_citations.py", "ch08-verify-citations.txt")):
    assert run(script, offline=True) == (ROOT / "recordings" / name).read_text(
        encoding="utf-8")

# The machine check is deterministic and needs no model.
check = run("ch08/verify_citations.py")
assert check == (ROOT / "recordings" / "ch08-verify-citations.txt").read_text(
    encoding="utf-8")
assert check.count("PASS") == 2 and check.count("FAIL") == 6
assert "number 200000 does not appear in any cited clause" in check
assert "is not in the evidence pack" in check

ex1 = run("solutions/ch08/ex1_wrong_deductible.py")
assert "caught: number 1000 does not appear in any cited clause" in ex1
ex2 = run("solutions/ch08/ex2_wrong_page.py")
assert "clause 3.2 page 9 is not in the evidence pack" in ex2

try:
    import langgraph  # noqa: F401
    import langchain_core  # noqa: F401
except ImportError:
    print("ch08 tests passed (offline and check only; LangGraph not installed)")
    sys.exit(0)

# Graph logic with a stand-in model: answered, asked, refused twice,
# and a bad draft refused by the check. No weights are downloaded.
sys.path.insert(0, str(ROOT / "ch08"))
from answer_graph import QUESTIONS, make_graph  # noqa: E402
from verify_citations import demo_pack  # noqa: E402


class StandInReply:
    def __init__(self, content):
        self.content = content


class StandInChat:
    def __init__(self, replies):
        self.replies = list(replies)

    def invoke(self, messages):
        return StandInReply(self.replies.pop(0))


def stand_in_pack(question, product, version):
    if version != "2024":
        return [], [], "no clauses are held"
    pack = [item for item in demo_pack() if item["authority"] == "policy"]
    for number, item in enumerate(pack, start=1):
        item["label"] = f"E{number}"
        item["score"] = 0.733
    return pack, ["faq-family-health-web (faq)"], ""


good = ('{"version": "2024", "answer": "Under the 2024 version, the '
        'illness waiting period is 60 days.", "citations": [{"product": '
        '"family-health", "version": "2024", "clause_id": "3.2", '
        '"page": 5}], "refused": false, "next_step": "Keep the schedule."}')
refusal = ('{"version": "2024", "answer": "not in evidence", '
           '"citations": [], "refused": true, "next_step": "Ask a person."}')
graph = make_graph(chat_model=StandInChat([good, refusal]),
                   pack_fn=stand_in_pack)
routes = []
for question in QUESTIONS:
    result = graph.invoke({"question": question})
    routes.append(result.get("route", "answered"))
assert routes == ["answered", "asked", "refused", "refused"], routes

bad = good.replace("60 days", "30 days")
graph = make_graph(chat_model=StandInChat([bad]), pack_fn=stand_in_pack)
result = graph.invoke({"question": QUESTIONS[0]})
assert result["route"] == "refused"
assert result["failures"] == ["number 30 does not appear in any cited clause"]

ex3 = run("solutions/ch08/ex3_standin_graph.py")
assert "Route: answered. Citation check passed." in ex3
assert "Route: asked." in ex3
print("ch08 tests passed")
