"""Print one harder-question run: route, pack, attempts, ending.
Book: Chapter 12, section 12.4
Run: python3 ch12/compare_versions.py
"""
from __future__ import annotations
import sys, textwrap
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from routes import difference_table


def show(result: dict) -> list[str]:
    """Print one run: route, path, pack, and ending."""
    lines = textwrap.wrap(f"Question: {result['question']}", 80)
    lines += textwrap.wrap(f"Route: {result['route']}. "
                           f"Path: {' -> '.join(result['visited'])}", 80)
    if result.get("subquestions"):
        lines.append("Sub-questions:")
        lines += [f"  - {item}" for item in result["subquestions"]]
    if result.get("dropped"):
        lines.append("Dropped by the guard:")
        lines += [f"  - {item}" for item in result["dropped"]]
    for attempt in result.get("attempts", []):
        lines += textwrap.wrap(
            f"Attempt {attempt['number']}: grade "
            f"{'passed' if not attempt['failures'] else 'failed'}"
            + ("" if not attempt["failures"] else
               ": " + "; ".join(attempt["failures"])), 80)
        if attempt.get("rewrite"):
            lines += textwrap.wrap(f"  Rewrite: {attempt['rewrite']}", 80)
        if attempt.get("rewrite_failures"):
            lines.append("  Rewrite rejected: "
                         + "; ".join(attempt["rewrite_failures"]))
    if result.get("evidence"):
        lines.append("Evidence pack:")
        lines += [f"  {item['label']} {item['product']} {item['version']} "
                  f"clause {item['clause_id']} page {item['page']} "
                  f"score {item['score']:.3f}"
                  for item in result["evidence"]]
    if result["route"] == "clarify":
        lines.append("Ending: clarification. No retrieval, no model call.")
        lines += textwrap.wrap(result["reason"], 80)
    elif result.get("ending") == "refused":
        lines.append(f"Ending: refused, because {result['reason']}.")
        lines += [f"  check failed: {failure}"
                  for failure in result.get("failures", [])]
        labels = ", ".join(item["label"]
                           for item in result.get("evidence", [])) or "none"
        lines.append(f"  Handover: question, {result['product']} "
                     f"{' and '.join(result['versions'])}, pack {labels}, "
                     "to a person.")
    else:
        answer = result["answer"]
        cites = "; ".join(f"{c['product']} {c['version']} clause "
                          f"{c['clause_id']} page {c['page']}"
                          for c in answer["citations"])
        lines.append("Ending: answered. Citation check passed.")
        lines += textwrap.wrap(f"Answer: {answer['answer']}", 80)
        lines += textwrap.wrap(f"Citations: {cites}", 80)
        if result["route"] == "compare":
            lines += difference_table(answer, result["evidence"])
        if str(answer.get("next_step") or "").strip():
            lines += textwrap.wrap(f"Next step: {answer['next_step']}", 80)
    return lines
