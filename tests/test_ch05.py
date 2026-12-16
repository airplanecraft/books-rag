"""Tests for Chapter 5 code and exercise solutions.
Book: Chapter 5, section 5.6
Run: python3 tests/test_ch05.py
"""

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent


def run(script: str, offline: bool = False) -> str:
    env = {**os.environ, "OFFLINE": "1"} if offline else None
    result = subprocess.run(
        [sys.executable, script], cwd=ROOT, capture_output=True,
        text=True, check=True, env=env)
    return result.stdout


# Offline replay is byte for byte, and needs no model.
for script, recording in (("ch05/embed_clauses.py", "ch05-embed-clauses.txt"),
                          ("ch05/nearest_neighbours.py",
                           "ch05-nearest-neighbours.txt")):
    recorded = (ROOT / "recordings" / recording).read_text(encoding="utf-8")
    assert run(script, offline=True) == recorded
offline = run("ch05/offline.py")
recorded = "".join((ROOT / "recordings" / name).read_text(encoding="utf-8")
                   for name in ("ch05-embed-clauses.txt",
                                "ch05-nearest-neighbours.txt"))
assert offline == recorded
assert "Spread across the five versions: 0.0055" in recorded
assert "home-guard     2025  3.2    0.7217" in recorded

# The shipped cache: shape, labels, and one vector per chunk.
cache = json.loads((ROOT / "ch05" / "embeddings.json").read_text(
    encoding="utf-8"))
assert cache["model"] == "qwen3-embedding:0.6b"
assert cache["dimension"] == 1024
assert len(cache["chunks"]) == 132
assert all(len(chunk["vector"]) == 1024 for chunk in cache["chunks"])
keys = {(chunk["metadata"]["product"], chunk["metadata"].get("version"),
         chunk["metadata"].get("clause_id") or chunk["metadata"].get("doc_id"))
        for chunk in cache["chunks"]}
assert len(keys) == 132
queries = json.loads((ROOT / "ch05" / "query-vectors.json").read_text(
    encoding="utf-8"))["queries"]
assert [query["name"] for query in queries] == [
    "en_waiting", "zh_waiting", "zh_dental", "en_waiting_no_prefix"]
assert all(len(query["vector"]) == 1024 for query in queries)

# Solutions run from the cache alone.
ex1 = run("solutions/ch05/ex1_clause_neighbours.py")
assert "family-health  2023  3.2    1.0000" in ex1
assert "family-health  2022  3.2    0.9877" in ex1
ex2 = run("solutions/ch05/ex2_storage_arithmetic.py")
assert "409,600,000 bytes (409.6 MB)" in ex2
ex3 = run("solutions/ch05/ex3_filter_before_rank.py")
assert "Filtered first to family-health 2024 (22 chunks)" in ex3
assert "family-health  2024  3.2    0.5869" in ex3
print("ch05 tests passed")
