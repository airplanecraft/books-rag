"""Draft facts and checkpoint inspection for chapter 14.
Book: Chapter 14, section 14.4
Run: python3 ch14/human_review.py
"""
from __future__ import annotations
import re, sqlite3, textwrap
from pathlib import Path
from typing import TypedDict

import yaml

ROOT = Path(__file__).parent.parent

def draft_facts(state: ReviewState) -> dict:
    corpus = yaml.safe_load(
        (ROOT / "corpus" / "clauses.yaml").read_text(encoding="utf-8"))
    clause = next(c for c in corpus["clauses"]
                  if c["product"] == "family-health"
                  and c["version"] == state["version"]
                  and c["clause_id"] == "3.2")
    days = clause["key_facts"]["illness_waiting_days"]
    return {"pack": [f"family-health {state['version']} clause 3.2 "
                      f"page {clause['page_start']}"],
            "draft": f"Clause 3.2 ({state['version']}, page "
                     f"{clause['page_start']}): the illness waiting "
                     f"period is {days} days."}
def inspect_and_delete(graph, connection, db_path, details) -> list:
    tables = [row[0] for row in connection.execute(
        "SELECT name FROM sqlite_master WHERE type='table' "
        "ORDER BY name")]
    counts = {thread: connection.execute(
        "SELECT COUNT(*) FROM checkpoints WHERE thread_id=?",
        (thread,)).fetchone()[0]
        for thread in ("case-approve", "case-refuse")}
    raw = db_path.read_bytes()
    found = {detail: raw.count(detail.encode())
             for detail in details}
    lines = [f"checkpoint file: workspace/{db_path.name}, "
             f"{len(raw)} bytes",
             f"  tables: {', '.join(tables)}",
             f"  checkpoint rows: case-approve {counts['case-approve']}, "
             f"case-refuse {counts['case-refuse']}",
             "  personal details in the file bytes: " +
             ", ".join(f"{d} x{n}" for d, n in found.items())]
    checkpointer = graph.checkpointer
    for thread in counts:
        checkpointer.delete_thread(thread)
    after = connection.execute(
        "SELECT COUNT(*) FROM checkpoints").fetchone()[0]
    lines.append(f"  after deleting both threads: {after} rows left")
    connection.close()
    return lines
# region: redact
PATTERNS = [(r"[\w.+-]+@[\w-]+\.[\w.]+", "[email]"),
            (r"\bFH-\d{4}-\d{4}\b", "[policy number]"),
            (r"\b\d{3}[- ]\d{3}[- ]\d{4}\b", "[phone]"),
            (r"(?<=I am )[A-Z][a-z]+ [A-Z][a-z]+", "[name]")]

def redact(text: str) -> str:
    """Strip personal details before the question enters graph state.
    Patterns catch the shapes they know: email, policy number, phone,
    and a name after 'I am'. Anything else passes through, which is
    why state fields are also a whitelist with no contact field."""
    for pattern, replacement in PATTERNS:
        text = re.sub(pattern, replacement, text)
    return text

class ReviewState(TypedDict, total=False):
    question: str        # redacted at intake, never the original
    product: str
    version: str
    pack: list           # clause pointers only, no clause text
    draft: str
    route: str
    human_decision: dict
    ending: str
# endregion
def open_graph(make_graph, db_path):
    from langgraph.checkpoint.sqlite import SqliteSaver
    db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(str(db_path), check_same_thread=False)
    return make_graph(SqliteSaver(connection)), connection
def start(thread: str, make_graph, db_path, question: str, redact) -> None:
    graph, connection = open_graph(make_graph, db_path)
    config = {"configurable": {"thread_id": thread}}
    result = graph.invoke(
        {"question": redact(question), "product": "family-health",
         "version": "2024"}, config)
    payload = result["__interrupt__"][0].value
    print(f"thread {thread}: paused at human_review")
    for label in ("question", "pack", "draft", "ask"):
        print(textwrap.fill(f"{label}: {payload[label]}", width=76,
                            initial_indent="  ",
                            subsequent_indent="    "))
    print("  this process exits; the run waits in the checkpoint")
    connection.close()
def resume(thread: str, decision: str, note: str, make_graph, db_path) -> None:
    from langgraph.types import Command
    graph, connection = open_graph(make_graph, db_path)
    config = {"configurable": {"thread_id": thread}}
    paused = graph.get_state(config)
    print(f"thread {thread}: new process reads paused state")
    print(f"  next node: {list(paused.next)}; "
          f"version {paused.values['version']}")
    result = graph.invoke(Command(resume={"decision": decision,
                                           "note": note}), config)
    print(f"  human decision: {result['human_decision']}")
    print(textwrap.fill(f"ending: {result['ending']}", width=76,
                        initial_indent="  ", subsequent_indent="    "))
    connection.close()
