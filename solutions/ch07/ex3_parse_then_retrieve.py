"""Exercise 3: parse the twelve fixed questions, then retrieve.
Book: Chapter 7, section 7.4
Run: python3 solutions/ch07/ex3_parse_then_retrieve.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parents[2] / "ch07"))
from parse_question import decide, parse_rules
from version_retriever import (build_store, count_hits, load_data,
                               make_retriever)

chunks, vectors, questions = load_data()
store = build_store(chunks, vectors)
agreed = found = wrong = 0
for question in questions:
    fields = parse_rules(question["question"])
    # The product comes from the policy record, as chapter 2 said;
    # most questions never name it.
    fields["product"] = fields["product"] or question["product"]
    decision = decide(fields)
    agreed += decision == question["version"]
    if decision.startswith("ask"):
        print(f"{question['id']}: {decision}")
        continue
    documents = make_retriever(store, fields["product"], decision,
                               k=5).invoke(question["question"])
    hit, bad = count_hits(documents, question)
    found += hit; wrong += bad
print(f"parsed decision matches expected version: {agreed} of {len(questions)}")
print(f"expected clause in top-5: {found} of {len(questions)}; "
      f"wrong-version hits: {wrong}")
store.client.close()
