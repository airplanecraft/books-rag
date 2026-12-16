"""Exercise 3: redact a new question, pause, approve, scan the file.
Book: Chapter 14, section 14.5
Run: python3 solutions/ch14/ex3_redact_and_resume.py
"""
import sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2] / "ch14"))
from human_review import make_graph
from langgraph.types import Command
from review_support import open_graph, redact

question = ("I am Sample Reader, policy FH-9999-0001, phone "
            "555-010-2030. My 2024 Family Health policy. Will my "
            "claim be paid?")
print(f"redacted: {redact(question)}")
with tempfile.TemporaryDirectory() as folder:
    db_path = Path(folder) / "checkpoints.sqlite"
    graph, connection = open_graph(make_graph, db_path)
    config = {"configurable": {"thread_id": "exercise"}}
    graph.invoke({"question": redact(question),
                  "product": "family-health", "version": "2024"}, config)
    result = graph.invoke(Command(resume={"decision": "approve",
                                           "note": "Facts only."}), config)
    print(f"ending: {result['ending']}")
    raw = db_path.read_bytes()
    for detail in ("Sample Reader", "FH-9999-0001", "555-010-2030"):
        print(f"{detail} in checkpoint bytes: "
              f"{raw.count(detail.encode())}")
    connection.close()
