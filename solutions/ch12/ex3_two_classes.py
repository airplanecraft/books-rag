"""Exercise 3: score compare and clarify on their own, from saved runs.
Book: Chapter 12, section 12.4
Run: python3 solutions/ch12/ex3_two_classes.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).parents[2]
sys.path.insert(0, str(ROOT / "ch12"))
import yaml
from scoring import class_counts

questions = {q["id"]: q for q in yaml.safe_load(
    (ROOT / "ch12" / "gold_subset.yaml").read_text("utf-8"))["questions"]}
records = json.loads((ROOT / "ch12" / "results.json").read_text("utf-8"))
records = records["records"]

# One blended figure over all 24 would hide which route owns a
# failure. Per class, every verdict names its own denominator.
for category in ("cross_version_compare", "version_unknown_clarify"):
    chosen = [r for r in records if r["category"] == category]
    print(f"{category}: {len(chosen)} questions")
    for record in chosen:
        print(f"  {record['id']} route {record['route']:<8} "
              f"ending {record['ending']}")
    totals = {}
    for record in chosen:
        for name, hit in class_counts(questions[record["id"]], record):
            hit_count, total = totals.get(name, (0, 0))
            totals[name] = (hit_count + (1 if hit else 0), total + 1)
    for name, (hit, total) in totals.items():
        print(f"  {name:<42} {hit} of {total}")
