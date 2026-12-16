"""Exercise 1: renewal-day and expired-policy-year cases.
Book: Chapter 2, section 2.5
Run: python3 solutions/ch02/ex1_2026_version.py
"""

import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2] / "ch02"))
from metadata_schema import applicable_version

bought, renewed = date(2023, 3, 1), date(2024, 3, 1)
print(applicable_version(bought, renewed, date(2024, 3, 1)))
print(applicable_version(bought, renewed, date(2025, 5, 10)))
