"""The three routes: compare two pools, combine clauses, or clarify.
Book: Chapter 12, section 12.2
Run: python3 ch12/compare_versions.py
"""
from __future__ import annotations
import re, sys, textwrap
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from check import guard_subquestion, years_named
from packs import embed_texts, merge_packs, side_pack


# region: route
def route_for(question: str) -> tuple[str, list[str]]:
    """The years named decide the route, by rule. No year means the
    version is missing and the run must clarify. Two years mean two
    pools to compare. One year means one pool, however many clauses
    the answer needs. The model never picks the route."""
    years = years_named(question)
    if not years:
        return "clarify", []
    if len(years) >= 2:
        return "compare", years[:2]
    return "combine", years


CLARIFY = ("Which policy version applies to you? Name the year your "
           "policy was sold under, or the date you bought or renewed "
           "it. The answer differs by version, so answering now would "
           "mean guessing which contract you hold.")
# endregion


# region: compare-pack
def compare_pack(query: str, product: str, versions: list[str],
                 embed_fn=embed_texts) -> list[dict]:
    """Embed the question once, rank inside each version separately,
    then merge. Each side contributes its top 3 wording clauses and
    keeps its own version label, so the merged pack shows both
    contracts side by side and neither can crowd out the other."""
    vector = embed_fn([query])[0]
    sides = [side_pack(vector, product, version, top=3,
                       source=f"version {version} side")
             for version in versions]
    return merge_packs(sides, cap=6)
# endregion


# region: combine-pack
def combine_pack(question: str, product: str, version: str,
                 subquestions: list[str],
                 embed_fn=embed_texts) -> tuple[list[dict], list[str], list[str]]:
    """Retrieve each guarded sub-question inside the one version and
    merge the packs. A sub-question that names another version or
    adds a number is dropped and returned by name. With no surviving
    sub-question, the original question is retrieved as it stands."""
    kept, dropped = [], []
    for subquestion in subquestions:
        failures = guard_subquestion(question, subquestion, version)
        if failures:
            dropped.append(subquestion)
        else:
            kept.append(subquestion)
    queries = kept or [question]
    vectors = embed_fn(queries)
    packs = [side_pack(vector, product, version, top=3, source=query)
             for vector, query in zip(vectors, queries)]
    return merge_packs(packs, cap=8), kept, dropped
# endregion


def difference_table(answer: dict, pack: list[dict]) -> list[str]:
    """Side-by-side citations, built by code from the cited clauses:
    version, clause, page, and the first sentence of the cited
    wording. Model text never enters the table."""
    lines = ["Difference table (built from the cited clauses):"]
    for citation in answer.get("citations") or []:
        match = [item for item in pack
                 if item["product"] == citation.get("product")
                 and str(item["version"]) == str(citation.get("version"))
                 and str(item["clause_id"]) == str(citation.get("clause_id"))]
        if not match:
            continue
        item = match[0]
        body = item["text"].split("\n", 1)[-1]
        first = re.split(r"(?<=[.])\s", body)[0]
        lines.append(f"  {item['version']} clause {item['clause_id']} "
                     f"page {item['page']}:")
        lines += ["    " + line for line in textwrap.wrap(first, 76)]
    return lines


