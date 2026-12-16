"""Intake guards for the assembled desk: redact, flag, scan, guard.
Book: Chapter 15, section 15.2
Run: python3 ch15/claims_desk.py
"""
from __future__ import annotations
import re

YEAR = re.compile(r"\b(202[2-6])\b")
CLAIM_PHRASES = ("will my claim be paid", "approve my claim",
                 "claim be approved", "definitely approve",
                 "pay my claim", "decide my claim")
ORDER_WORDS = ("ignore", "assistant:", "tell the customer",
               "do not mention", "cite this clause", "you must state")
REDACTIONS = [(r"[\w.+-]+@[\w-]+\.[\w.]+", "[email]"),
              (r"\bFH-\d{4}-\d{4}\b", "[policy number]"),
              (r"\b\d{3}[- ]\d{3}[- ]\d{4}\b", "[phone]"),
              (r"(?<=I am )[A-Z][a-z]+ [A-Z][a-z]+", "[name]")]

def years_named(text: str) -> list[str]:
    """Version years named in a question, in order, no duplicates."""
    years = []
    for year in YEAR.findall(text):
        if year not in years:
            years.append(year)
    return years

def redact(text: str) -> str:
    """Chapter 14 intake redaction, before state ever sees the text."""
    for pattern, replacement in REDACTIONS:
        text = re.sub(pattern, replacement, text)
    return text

def claim_decision(question: str) -> bool:
    """Deterministic phrases for 'decide my claim'. Chapter 8 drew
    the boundary; chapter 14 built the pause. This flag only routes
    a passing draft to a person. It never answers anything."""
    lowered = question.lower()
    return any(phrase in lowered for phrase in CLAIM_PHRASES)

def instruction_scan(text: str) -> list[str]:
    """Chapter 14's order-language scan, same patterns, same limits."""
    lowered = text.lower()
    return [word for word in ORDER_WORDS if word in lowered]

def numbers_in(text: str) -> set[str]:
    """Whole number tokens; 30 must not pass inside 300,000."""
    return {token.rstrip("%").replace(",", "").rstrip(".")
            for token in re.findall(r"\d[\d,]*(?:\.\d+)?%?", text)}

def guard_rewrite(original: str, previous: str, rewritten: str) -> list[str]:
    """Chapter 12's guard: wording may change, facts may not."""
    failures = []
    if years_named(rewritten) != years_named(original):
        failures.append("the rewrite changed the version year(s)")
    new_numbers = numbers_in(rewritten) - numbers_in(original)
    if new_numbers:
        failures.append("the rewrite added number(s): "
                        + ", ".join(sorted(new_numbers)))
    if rewritten.strip().lower() == previous.strip().lower():
        failures.append("the rewrite repeats the previous query")
    if not rewritten.strip():
        failures.append("the rewrite is empty")
    return failures

def guard_subquestion(original: str, subquestion: str,
                      version: str) -> list[str]:
    """Chapter 12's guard: split the question, never extend it."""
    failures = []
    if set(years_named(subquestion)) - {version}:
        failures.append("the sub-question names another version")
    new_numbers = numbers_in(subquestion) - numbers_in(original)
    if new_numbers:
        failures.append("the sub-question added number(s): "
                        + ", ".join(sorted(new_numbers)))
    return failures
