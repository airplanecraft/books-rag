"""Print one desk run: path, pack, repairs, ending, citations.
Book: Chapter 15, section 15.2
Run: python3 ch15/claims_desk.py
"""
from __future__ import annotations
import subprocess, sys, textwrap
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from desk_graph import open_graph

def show(result: dict) -> list[str]:
    lines = [f"Path: {' -> '.join(result.get('visited', []))}"]
    if result.get("evidence"):
        lines.append("Evidence pack:")
        lines += [f"  {i['label']} {i['product']} {i['version']} clause "
                  f"{i['clause_id']} page {i['page']} score {i['score']:.3f}"
                  for i in result["evidence"]]
    if result.get("kept_out"):
        lines.append(f"Kept out: {', '.join(result['kept_out'])}")
    for repair in result.get("repairs", []):
        lines.append(f"Repair logged: {repair}")
    ending = result.get("ending", "answered")
    lines.append(f"Ending: {ending}"
                 + (f", because {result['reason']}." if result.get("reason")
                    and ending == "refused" else "."))
    if ending == "answered" and result.get("answer"):
        lines += textwrap.wrap(f"Answer: {result['answer']['answer']}", 88)
        cites = "; ".join(f"{c['product']} {c['version']} clause "
                          f"{c['clause_id']} page {c['page']}"
                          for c in result["answer"].get("citations", []))
        lines.append(f"Citations: {cites}")
        if result.get("reason"):
            lines += textwrap.wrap(f"Note: {result['reason']}.", 88)
    for failure in result.get("failures", []):
        lines.append(f"  check failed: {failure}")
    for failure in result.get("grade_failures", []):
        if ending == "refused":
            lines.append(f"  grade failed: {failure}")
    return lines

def run_scenario(name: str, scenario: dict) -> list[str]:
    graph, connection = open_graph()
    config = {"configurable": {"thread_id": name}}
    result = graph.invoke(dict(scenario), config)
    connection.close()
    return show(result)

def subprocess_lines(arguments: list[str]) -> list[str]:
    result = subprocess.run([sys.executable,
                             str(Path(__file__).parent / "claims_desk.py"),
                             *arguments],
                            capture_output=True, text=True, check=True)
    return result.stdout.rstrip().splitlines()

