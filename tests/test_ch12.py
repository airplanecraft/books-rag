"""Tests for Chapter 12 code and exercise solutions.
Book: Chapter 12, section 12.8
Run: python3 tests/test_ch12.py
"""

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
NAMES = ("ch12-compare-versions.txt", "ch12-rewrite-retry.txt",
         "ch12-gold-run.txt", "ch12-score-harder.txt")

def run(script: str, offline: bool = False) -> str:
    env = {**os.environ, "OFFLINE": "1"} if offline else None
    result = subprocess.run(
        [sys.executable, script], cwd=ROOT, capture_output=True,
        text=True, check=True, env=env)
    return result.stdout

recorded = "".join((ROOT / "recordings" / name).read_text(encoding="utf-8")
                   for name in NAMES)
assert run("ch12/offline.py") == recorded
for script, name in (("ch12/compare_versions.py", NAMES[0]),
                     ("ch12/rewrite_retry.py", NAMES[1]),
                     ("ch12/gold_run.py", NAMES[2]),
                     ("ch12/score_harder.py", NAMES[3])):
    assert run(script, offline=True) == (ROOT / "recordings" / name).read_text(
        encoding="utf-8"), script

# Re-scoring the saved runs reproduces the recorded scorecard.
assert run("ch12/score_harder.py") == (ROOT / "recordings" / NAMES[3]).read_text(
    encoding="utf-8")

results = json.loads((ROOT / "ch12" / "results.json").read_text("utf-8"))
records = results["records"]
assert len(records) == 24, len(records)
assert sum(r["category"] == "cross_version_compare" for r in records) == 10
assert sum(r["category"] == "multi_hop" for r in records) == 8
assert sum(r["category"] == "version_unknown_clarify" for r in records) == 6
assert all(r["ending"] in ("answered", "clarified", "refused") for r in records)
assert all(r["retries"] <= 2 for r in records)
clarify = [r for r in records if r["category"] == "version_unknown_clarify"]
assert all(r["route"] == "clarify" and not r["pack"] for r in clarify)

sys.path.insert(0, str(ROOT / "ch12"))
from check import guard_rewrite, guard_subquestion, verify_answer  # noqa: E402
from harder_graph import make_graph, run_question  # noqa: E402
from packs import grade_retrieval  # noqa: E402
from routes import route_for  # noqa: E402

assert route_for("How long is the waiting period?") == ("clarify", [])
assert route_for("Dental in 2022 versus 2026?") == (
    "compare", ["2022", "2026"])
assert route_for("My 2025 outpatient bill is large.") == (
    "combine", ["2025"])
assert guard_rewrite("My 2024 policy. Teeth?", "My 2024 policy. Teeth?",
                     "2025 dental limit")
assert guard_rewrite("My 2024 policy. Teeth?", "x",
                     "2024 dental limit USD 100")
assert not guard_rewrite("My 2024 policy. Teeth?", "x",
                         "2024 dental treatment reimbursement")
assert guard_subquestion("My 2025 bill", "2024 deductible?", "2025")
assert not guard_subquestion("My 2025 bill", "2025 deductible?", "2025")

def item(version="2024", clause="3.2", score=0.7, text="60 days."):
    return {"label": "E1", "product": "family-health", "version": version,
            "clause_id": clause, "page": 5, "authority": "policy",
            "score": score, "source": "", "text": text}

assert grade_retrieval([item(score=0.4)], ["2024"])
assert not grade_retrieval([item()], ["2024"])
assert grade_retrieval([item()], ["2024", "2025"])  # one side missing

answer = {"versions": ["2024", "2025"],
          "answer": "2024: 60 days. 2025: 30 days.",
          "citations": [{"product": "family-health", "version": "2024",
                         "clause_id": "3.2", "page": 5}],
          "refused": False}
pack = [item(), {**item("2025", text="30 days."), "label": "E2"}]
failures = verify_answer(answer, pack, ["2024", "2025"])
assert "no citation from version 2025" in failures

sequence = [[item(score=0.4)], [item()]]
graph = make_graph(
    chat_model=object(), retrieve_fn=lambda state: sequence.pop(0),
    rewrite_fn=lambda chat, question: "2024 illness waiting period",
    draft_fn=lambda chat, question, pack, versions: {
        "versions": ["2024"], "answer": "Under 2024, 60 days.",
        "citations": [{"product": "family-health", "version": "2024",
                       "clause_id": "3.2", "page": 5}],
        "refused": False})
result = run_question(graph, "My 2024 policy waiting?")
assert result["ending"] == "answered" and result["retries"] == 1

calls = {"count": 0}

def rewrite(chat, question):
    calls["count"] += 1
    return question + " clause wording" * calls["count"]

graph = make_graph(
    chat_model=object(), retrieve_fn=lambda state: [item(score=0.4)],
    rewrite_fn=rewrite,
    draft_fn=lambda *args: (_ for _ in ()).throw(AssertionError("no draft")))
result = run_question(graph, "My 2024 policy. Dog bills?")
assert result["ending"] == "refused" and result["retries"] == 2
assert len(result["attempts"]) == 3

ex1 = run("solutions/ch12/ex1_retry_limit.py")
assert "Retry limit 1: rewrites 1, attempts 2" in ex1
assert "Retry limit 2: rewrites 2, attempts 3" in ex1
ex2 = run("solutions/ch12/ex2_difference_table.py")
assert "Difference table" in ex2
ex3 = run("solutions/ch12/ex3_two_classes.py")
assert "cross_version_compare: 10 questions" in ex3
assert "version_unknown_clarify: 6 questions" in ex3
print("ch12 tests passed")
