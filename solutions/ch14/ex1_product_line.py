"""Exercise 1: a Trip Safe customer asks the waiting question.
Book: Chapter 14, section 14.2
Run: python3 solutions/ch14/ex1_product_line.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2] / "ch14"))
from permission_filter import (DRILL_DOCUMENTS, QUESTION, allowed_roles,
                               permission_filter)
from store_build import build_store, chunks_with_payload, show

# The session product line changes; the question text does not.
# Prediction: forbidden hits stay 0, the top hit is a Trip Safe
# clause, and no Family Health document appears at all.
store = build_store(chunks_with_payload(DRILL_DOCUMENTS, allowed_roles),
                    DRILL_DOCUMENTS)
hits = store.similarity_search_with_score(
    QUESTION, k=10,
    filter=permission_filter("customer", "2024", "trip-safe", False))
for line in show("Customer, trip-safe, no rider bought", hits,
                 "customer", "trip-safe", False):
    print(line)
store.client.close()
