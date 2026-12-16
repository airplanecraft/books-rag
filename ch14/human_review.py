"""Pause for a person, resume in a new process, inspect the snapshot.
Book: Chapter 14, section 14.4
Run: python3 ch14/human_review.py
"""
from __future__ import annotations
import os, subprocess, sys
from pathlib import Path


ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(Path(__file__).parent))
from review_support import (ReviewState, draft_facts, inspect_and_delete,
                            open_graph, redact, resume, start)
RECORDING = ROOT / "recordings" / "ch14-human-review.txt"
DB_PATH = ROOT / "workspace" / "ch14-checkpoints.sqlite"
QUESTION = ("I am Drill Person, policy FH-0000-1234, email "
            "drill@example.com. My 2024 Family Health policy. I was "
            "treated on day 45. Will my claim be paid?")
PERSONAL_DETAILS = ["Drill Person", "FH-0000-1234", "drill@example.com"]
# region: graph
def human_review(state: ReviewState) -> dict:
    """Pause here. interrupt hands the person the redacted question,
    the pack pointers, and the draft, then stops the run. The graph
    continues only when a resume value arrives, in this process or
    a later one. The decision is data from a person, never model
    text, and no node after this one can overrule it."""
    from langgraph.types import interrupt
    decision = interrupt({
        "ask": "Approve issuing these clause facts, or refuse? "
               "The claim decision is not the system's to make.",
        "question": state["question"], "pack": state["pack"],
        "draft": state["draft"]})
    return {"human_decision": decision,
            "route": decision.get("decision", "refuse")}
# endregion
def finish(state: ReviewState) -> dict:
    if state["route"] == "approve":
        return {"ending": "answered: " + state["draft"] + " Whether "
                "this claim is paid stays with the claims team."}
    return {"ending": "refused: no conclusion issued; question, pack, "
            "and draft handed to a person."}

def make_graph(checkpointer):
    from langgraph.graph import END, START, StateGraph
    builder = StateGraph(ReviewState)
    builder.add_node("draft_facts", draft_facts)
    builder.add_node("human_review", human_review)
    builder.add_node("finish", finish)
    builder.add_edge(START, "draft_facts")
    builder.add_edge("draft_facts", "human_review")
    builder.add_edge("human_review", "finish")
    builder.add_edge("finish", END)
    return builder.compile(checkpointer=checkpointer)
def demo() -> str:
    if DB_PATH.exists():
        DB_PATH.unlink()
    steps = [("Process 1: start, then exit at the pause",
              ["--start", "case-approve"]),
             ("Process 2: resume with approval",
              ["--resume", "case-approve", "approve",
               "Facts may be issued."]),
             ("Process 3: start a second case",
              ["--start", "case-refuse"]),
             ("Process 4: resume with refusal",
              ["--resume", "case-refuse", "refuse",
               "Needs claim facts first."])]
    lines = ["The typed question carries an invented name, policy",
             "number, and email address. It is never printed or",
             "stored as typed; intake redacts it first.", ""]
    for title, arguments in steps:
        lines.append(title)
        result = subprocess.run(
            [sys.executable, __file__, *arguments],
            capture_output=True, text=True, check=True)
        lines += result.stdout.rstrip().splitlines() + [""]
    lines.append("Inspect the checkpoint file itself")
    graph, connection = open_graph(make_graph, DB_PATH)
    lines += inspect_and_delete(graph, connection, DB_PATH,
                                PERSONAL_DETAILS)
    return "\n".join(lines) + "\n"

if __name__ == "__main__":
    if os.environ.get("OFFLINE") == "1":
        print(RECORDING.read_text(encoding="utf-8"), end="")
    elif len(sys.argv) > 1 and sys.argv[1] == "--start":
        start(sys.argv[2], make_graph, DB_PATH, QUESTION, redact)
    elif len(sys.argv) > 1 and sys.argv[1] == "--resume":
        resume(sys.argv[2], sys.argv[3], sys.argv[4], make_graph, DB_PATH)
    else:
        output = demo(); print(output, end="")
        if "--record" in sys.argv:
            RECORDING.parent.mkdir(parents=True, exist_ok=True)
            RECORDING.write_text(output, encoding="utf-8")
            print(f"[recorded to {RECORDING.name}]")
