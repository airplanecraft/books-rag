"""Exercise 2: the keyword column, split by category.
Book: Chapter 11, section 11.4
Run: python3 solutions/ch11/ex2_keyword_categories.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2] / "ch11"))
from data import MAIN
from hybrid_search import rankings
from measures import categories

questions, runs = rankings()
for line in categories(questions, runs):
    print(line)
