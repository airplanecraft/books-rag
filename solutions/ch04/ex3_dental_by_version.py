"""Exercise 3: Clause 5.4 in every Family Health version, from chunks.
Book: Chapter 4, section 4.2
Run: python3 solutions/ch04/ex3_dental_by_version.py
"""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2] / "ch04"))
from chunk_by_clause import clause_chunks, load_corpus

chunks = clause_chunks(load_corpus())
keys = {(c["metadata"]["product"], c["metadata"]["version"],
         c["metadata"]["clause_id"]) for c in chunks}
print(f"unique chunk keys: {len(keys)} of {len(chunks)}")
for chunk in chunks:
    meta = chunk["metadata"]
    if meta["product"] == "family-health" and meta["clause_id"] == "5.4":
        amounts = re.findall(r"USD [\d,]+", chunk["text"])
        print(f"{meta['version']} Clause 5.4: "
              f"{amounts[0] if amounts else 'no amount stated'}")
