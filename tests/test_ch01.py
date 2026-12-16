"""Run the Chapter 1 demo, its offline replay, and the three solutions.
Book: Chapter 1, section 1.5
Run: python tests/test_ch01.py
"""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def run(script: str) -> str:
    done = subprocess.run(
        [sys.executable, script],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=True,
    )
    return done.stdout


def test_demo_matches_recording() -> None:
    recording = (ROOT / "recordings" / "ch01-wrong-version.txt").read_text(
        encoding="utf-8"
    )
    assert run("ch01/wrong_version.py") == recording
    assert run("ch01/offline.py") == recording


def test_ex1_2025_question() -> None:
    out = run("solutions/ch01/ex1_2025_question.py")
    assert "30 days [§3.2 · 2025 · p.5]" in out
    assert "60 days [§3.2 · 2023 · p.5]" in out


def test_ex2_three_versions() -> None:
    out = run("solutions/ch01/ex2_three_versions.py")
    assert "30 days [§3.2 · 2025 · p.5]" in out
    assert "90 days [§3.2 · 2022 · p.5]" in out
    assert "breaks ties" in out


def test_ex3_both_versions_and_faults() -> None:
    out = run("solutions/ch01/ex3_both_versions.py")
    assert "60 days [§3.2 · 2023 · p.5]" in out
    assert "30 days [§3.2 · 2025 · p.5]" in out
    # Fault injection: mistyped version and wrong product both refuse.
    assert out.count("I cannot answer: no clause matches") == 2


def test_product_filter_and_empty_pool() -> None:
    sys.path.insert(0, str(ROOT / "ch01"))
    from common import Clause, answer_top, retrieve
    from wrong_version import CLAUSES, QUESTION

    travel = Clause(
        product="trip-safe", version="2023", clause_id="3.2", page=5,
        text=CLAUSES[0].text,
    )
    ranked = retrieve(
        [*CLAUSES, travel], QUESTION,
        product="family-health", version="2023",
    )
    assert [clause.product for _, clause in ranked] == ["family-health"]
    assert answer_top([]).startswith("I cannot answer")
    assert retrieve(CLAUSES, QUESTION, product="trip-safe", version="2023") == []


if __name__ == "__main__":
    test_demo_matches_recording()
    test_ex1_2025_question()
    test_ex2_three_versions()
    test_ex3_both_versions_and_faults()
    test_product_filter_and_empty_pool()
    print("ch01: all checks passed")
