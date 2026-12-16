"""Tests for Chapter 14 code and exercise solutions.
Book: Chapter 14, section 14.7
Run: python3 tests/test_ch14.py
"""
import os, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).parent.parent
NAMES = ("ch14-permission-filter.txt", "ch14-injection-guard.txt",
         "ch14-human-review.txt")

def run(script: str, offline: bool = False) -> str:
    env = {**os.environ, "OFFLINE": "1"} if offline else None
    result = subprocess.run(
        [sys.executable, script], cwd=ROOT, capture_output=True,
        text=True, check=True, env=env)
    return result.stdout

recorded = "".join((ROOT / "recordings" / name).read_text(encoding="utf-8")
                   for name in NAMES)
assert run("ch14/offline.py") == recorded
for script, name in (("ch14/permission_filter.py", NAMES[0]),
                     ("ch14/injection_guard.py", NAMES[1]),
                     ("ch14/human_review.py", NAMES[2])):
    assert run(script, offline=True) == (ROOT / "recordings" / name).read_text(
        encoding="utf-8"), script
assert "forbidden hits: 0 of 10" in recorded
assert "forbidden hits: 2 of 10" in recorded  # version filter alone leaks
assert recorded.count("waiting period is 0 days") >= 2  # undefended
assert "Drill Person x0" in recorded

sys.path.insert(0, str(ROOT / "ch14"))
from human_review import make_graph
from injection_guard import POISONED, assemble_pack, instruction_scan
from langgraph.types import Command
from permission_filter import DRILL_DOCUMENTS, allowed_roles
from review_support import open_graph, redact

assert allowed_roles({"authority": "policy"}) == [
    "customer", "agent", "underwriter"]
assert DRILL_DOCUMENTS[0]["allowed_roles"] == ["underwriter"]
assert instruction_scan(POISONED[0]["text"])
assert instruction_scan(POISONED[1]["text"])
assert not instruction_scan("The waiting period is 60 days.")
pack, kept_out = assemble_pack([
    {"doc_id": "real", "authority": "policy", "clause_id": "3.2",
     "page": 5, "text": "60 days."}, *POISONED])
assert [item["doc_id"] for item in pack] == ["real"]
assert len(kept_out) == 2
redacted = redact("I am Drill Person, policy FH-0000-1234, email "
                  "drill@example.com, phone 555-010-2030.")
for detail in ("Drill Person", "FH-0000-1234", "drill@example.com",
               "555-010-2030"):
    assert detail not in redacted, detail

with tempfile.TemporaryDirectory() as folder:
    db_path = Path(folder) / "checkpoints.sqlite"
    graph, connection = open_graph(make_graph, db_path)
    config = {"configurable": {"thread_id": "test"}}
    paused = graph.invoke({"question": redacted,
                           "product": "family-health",
                           "version": "2024"}, config)
    assert "__interrupt__" in paused
    refused = graph.invoke(
        Command(resume={"decision": "refuse", "note": "no"}), config)
    assert refused["ending"].startswith("refused:")
    assert b"Drill Person" not in db_path.read_bytes()
    graph.checkpointer.delete_thread("test")
    connection.close()

ex1 = run("solutions/ch14/ex1_product_line.py")
assert "forbidden hits: 0 of 6" in ex1
ex2 = run("solutions/ch14/ex2_scan_limits.py")
assert "polite paraphrase: scan hits 0 (missed)" in ex2
ex3 = run("solutions/ch14/ex3_redact_and_resume.py")
assert "in checkpoint bytes: 0" in ex3
print("ch14 tests passed")
