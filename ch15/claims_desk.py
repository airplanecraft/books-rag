"""The claims-desk assistant: every earlier piece, one graph.
Book: Chapter 15, section 15.2
Run: python3 ch15/claims_desk.py
"""
from __future__ import annotations
import os, sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
RECORDING = ROOT / "recordings" / "ch15-claims-desk.txt"
if __name__ == "__main__" and os.environ.get("OFFLINE") == "1":
    print(RECORDING.read_text(encoding="utf-8"), end=""); sys.exit(0)

import json, subprocess, textwrap
sys.path.insert(0, str(Path(__file__).parent))
from desk_graph import DB_PATH, open_graph
from desk_show import run_scenario, show, subprocess_lines
from desk_model import CHAT_MODEL
from desk_retrieval import EMBED_MODEL

SCENARIOS = {
    "answered": {"question": "My Family Health policy is the 2024 "
                  "version. How long is the illness waiting period?",
                  "role": "agent"},
    "clarify": {"question": "How long is the waiting period on my policy?",
                "role": "customer", "product_line": "family-health"},
    "compare": {"question": "We renewed from the 2024 wording to 2025. "
                 "What changed about the illness waiting period?",
                 "role": "agent"},
    "refused": {"question": "My Family Health policy is the 2024 "
                 "version. Does it cover my dog's vet bills?",
                 "role": "agent"},
    "human": {"question": "My 2024 Family Health policy. I was treated "
               "on day 45. Will my claim be paid?", "role": "agent"},
}

def demo() -> str:
    if DB_PATH.exists():
        DB_PATH.unlink()
    lines = [f"Chat model: {CHAT_MODEL} (think false, temperature 0). "
             f"Embedding: {EMBED_MODEL}.",
             "Switches: use_hybrid=False, use_rerank=False "
             "(chapter 11 verdict).", ""]
    lines += ["Scenario 1, answered (agent session):",
              f"Question: {SCENARIOS['answered']['question']}"]
    lines += run_scenario("answered", SCENARIOS["answered"]) + [""]
    lines += ["Scenario 2, clarify across processes (customer session):",
              f"Question: {SCENARIOS['clarify']['question']}",
              "Process 1: start, then exit at the pause"]
    lines += subprocess_lines(["--start", "clarify"]) + [
        "Process 2: resume with version 2024"]
    lines += subprocess_lines(
        ["--resume", "clarify", json.dumps({"version": "2024"})]) + [""]
    lines += ["Scenario 3, compare two versions (agent session):",
              f"Question: {SCENARIOS['compare']['question']}"]
    lines += run_scenario("compare", SCENARIOS["compare"]) + [""]
    lines += ["Scenario 4, refused (agent session):",
              f"Question: {SCENARIOS['refused']['question']}"]
    lines += run_scenario("refused", SCENARIOS["refused"]) + [""]
    lines += ["Scenario 5, claim decision across processes:",
              f"Question: {SCENARIOS['human']['question']}",
              "Process 1: start, then exit at the pause"]
    lines += subprocess_lines(["--start", "human"]) + [
        "Process 2: resume with refusal"]
    lines += subprocess_lines(["--resume", "human", json.dumps(
        {"decision": "refuse",
         "note": "Draft decides the claim; clause facts only."})]) + [""]
    graph, connection = open_graph()
    for name in SCENARIOS:
        graph.checkpointer.delete_thread(name)
    rows = connection.execute(
        "SELECT COUNT(*) FROM checkpoints").fetchone()[0]
    connection.close()
    lines.append(f"Finished threads deleted; checkpoint rows left: {rows}.")
    return "\n".join(lines) + "\n"

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--start":
        name = sys.argv[2]
        graph, connection = open_graph()
        result = graph.invoke(dict(SCENARIOS[name]),
                              {"configurable": {"thread_id": name}})
        payload = result["__interrupt__"][0].value
        print(f"thread {name}: paused; this process exits")
        for label in ("ask", "question", "pack", "draft"):
            if label in payload:
                print(textwrap.fill(f"{label}: {payload[label]}", width=76,
                                    initial_indent="  ",
                                    subsequent_indent="    "))
        connection.close()
    elif len(sys.argv) > 1 and sys.argv[1] == "--resume":
        from langgraph.types import Command
        name = sys.argv[2]
        graph, connection = open_graph()
        config = {"configurable": {"thread_id": name}}
        paused = graph.get_state(config)
        print(f"thread {name}: new process reads paused state")
        print(f"  next node: {list(paused.next)}")
        result = graph.invoke(Command(resume=json.loads(sys.argv[3])), config)
        for line in show(result):
            print(line)
        connection.close()
    else:
        output = demo(); print(output, end="")
        if "--record" in sys.argv:
            RECORDING.parent.mkdir(parents=True, exist_ok=True)
            RECORDING.write_text(output, encoding="utf-8")
            print(f"[recorded to {RECORDING.name}]")
