"""Exercise 2: an explicit version that disagrees with the dates.
Book: Chapter 7, section 7.2
Run: python3 solutions/ch07/ex2_conflicting_version.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2] / "ch07"))
from parse_question import decide, parse_rules

questions = [
    "My 2025 Family Health policy started on 2023-03-01. "
    "What is my annual limit?",
    "My 2032 Family Health policy: how long is the waiting period?",
    "How long is the waiting period on my policy?",
]
for question in questions:
    fields = parse_rules(question)
    print(question)
    print(f"  fields: {fields}")
    print(f"  decision: {decide(fields)}")
