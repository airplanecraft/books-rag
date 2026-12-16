"""Exercise 2: build the difference table for another compare question.
Book: Chapter 12, section 12.2
Run: python3 solutions/ch12/ex2_difference_table.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).parents[2]
sys.path.insert(0, str(ROOT / "ch12"))
from routes import difference_table

results = json.loads((ROOT / "ch12" / "results.json").read_text("utf-8"))
record = next(r for r in results["records"] if r["id"] == "G039")
cache = json.loads((ROOT / "ch05" / "embeddings.json").read_text())
texts = {(chunk["metadata"].get("version"), chunk["metadata"]["clause_id"]):
         chunk["text"] for chunk in cache["chunks"]
         if chunk["metadata"]["authority"] == "policy"
         and chunk["metadata"]["product"] == "family-health"}

# The saved pack carries labels and scores, not texts. The table is
# rebuilt from the cited clauses themselves, exactly as in the demo.
pack = [{**item, "text": texts[(item["version"], item["clause_id"])]}
        for item in record["pack"]]
print(f"Question: {record['question']}")
print(f"Ending: {record['ending']}.")
for line in difference_table(record["answer"] or {}, pack):
    print(line)
