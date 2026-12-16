"""Tests for Chapter 15 code and exercise solutions.
Book: Chapter 15, section 15.7
Run: python3 tests/test_ch15.py
"""
import os, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).parent.parent
NAMES = ("ch15-claims-desk.txt", "ch15-acceptance.txt")

def run(script: str, offline: bool = False) -> str:
    env = {**os.environ, "OFFLINE": "1"} if offline else None
    result = subprocess.run(
        [sys.executable, script], cwd=ROOT, capture_output=True,
        text=True, check=True, env=env)
    return result.stdout

recorded = "".join((ROOT / "recordings" / name).read_text(encoding="utf-8")
                   for name in NAMES)
assert run("ch15/offline.py") == recorded
for script, name in (("ch15/claims_desk.py", NAMES[0]),
                     ("ch15/acceptance.py", NAMES[1])):
    assert run(script, offline=True) == (ROOT / "recordings" / name).read_text(
        encoding="utf-8"), script
assert "use_hybrid=False, use_rerank=False" in recorded
assert "recall@5 (strict)" in recorded and "47/50" in recorded
assert "version accuracy (top-5)" in recorded and "207/207" in recorded
assert "Version-field shape faults: 10" in recorded
assert "G058" in recorded
assert "checkpoint rows left: 0" in recorded

sys.path.insert(0, str(ROOT / "ch15"))
from desk_check import repair_versions, verify_answer
from desk_graph import make_graph
from desk_guards import claim_decision, redact
from desk_retrieval import chunks, in_pool
from desk_switches import DeskConfig
from langgraph.checkpoint.memory import MemorySaver
from langgraph.types import Command

assert DeskConfig().use_hybrid is False
assert DeskConfig().use_rerank is False
assert claim_decision("Will my claim be paid?")
assert not claim_decision("How long is the waiting period?")
redacted = redact("I am Drill Person, policy FH-0000-1234, "
                  "email drill@example.com.")
for detail in ("Drill Person", "FH-0000-1234", "drill@example.com"):
    assert detail not in redacted, detail
customer = {"role": "customer", "product_line": "family-health",
            "rider": False}
rider = next(c["metadata"] for c in chunks()
             if c["metadata"].get("doc_id")
             == "endorsement-2024-dental-rider")
assert not in_pool(rider, customer, "family-health", "2024")
assert in_pool(rider, {**customer, "rider": True},
               "family-health", "2024")
pack = [{"product": "family-health", "version": "2024",
         "clause_id": "3.2", "page": 5,
         "text": "illness waiting period 60 days"}]
cite = [{"product": "family-health", "version": "2024",
         "clause_id": "3.2", "page": 5}]
draft = {"versions": ["60 days"],
         "answer": "Under 2024 the waiting period is 60 days.",
         "citations": cite, "refused": False}
assert repair_versions(draft, pack, ["2024"])
assert not verify_answer(draft, pack, ["2024"])
wrong_year = {**draft, "versions": ["2025"]}
assert not repair_versions(wrong_year, pack, ["2024"])
assert verify_answer(wrong_year, pack, ["2024"])

target = next(c["vector"] for c in chunks()
              if c["metadata"].get("clause_id") == "3.2"
              and c["metadata"].get("version") == "2024")
def embed(texts: list) -> list:
    return [target for _ in texts]
def split(chat, question: str) -> list:
    return [question]
def rewrite(chat, question: str) -> str:
    return question + " waiting period clause"
def draft_answer(chat, question: str, pack: list, versions: list) -> dict:
    item = pack[0]
    return {"versions": ["60 days"],
            "answer": f"Under {versions[0]} the waiting period is 60 days.",
            "citations": [{"product": item["product"],
                           "version": item["version"],
                           "clause_id": item["clause_id"],
                           "page": item["page"]}],
            "refused": False, "next_step": "Check the start date."}
graph = make_graph(checkpointer=MemorySaver(), chat_model=object(),
                   embed_fn=embed, split_fn=split, rewrite_fn=rewrite,
                   draft_fn=draft_answer)
config = {"configurable": {"thread_id": "test-clarify"}}
paused = graph.invoke({"question": "How long is the waiting period?",
                       "role": "customer",
                       "product_line": "family-health"}, config)
assert "__interrupt__" in paused
resumed = graph.invoke(Command(resume={"version": "2024"}), config)
assert resumed["answer"]["citations"]
assert resumed["repairs"]
config = {"configurable": {"thread_id": "test-human"}}
paused = graph.invoke(
    {"question": "My 2024 policy. Will my claim be paid?",
     "role": "agent"}, config)
assert "__interrupt__" in paused
resumed = graph.invoke(
    Command(resume={"decision": "approve"}), config)
assert resumed["ending"] == "answered"
assert "claims team" in resumed["reason"]

ex1 = run("solutions/ch15/ex1_switch_on.py")
assert "dense recall@5: 47/50" in ex1
ex2 = run("solutions/ch15/ex2_repair_guard.py")
assert "declared ['2025']: repairs 0, failures 1" in ex2
ex3 = run("solutions/ch15/ex3_new_corpus_gate.py")
assert "Gate: FAIL" in ex3
print("ch15 tests passed")
