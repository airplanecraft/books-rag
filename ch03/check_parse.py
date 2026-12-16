"""Check parsed clauses against the corpus source data, all five versions.
Book: Chapter 3, section 3.5
Run: python3 ch03/check_parse.py
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import yaml

from load_clauses import attach_tables, load_wording

ROOT = Path(__file__).parent.parent
VERSIONS = ["2022", "2023", "2024", "2025", "2026"]


def expected_table(clauses: dict) -> list:
    def money(value: int) -> str:
        return f"USD {value:,}"

    return [
        ["Benefit", "Limit"],
        ["Annual limit", money(clauses["4.1"]["key_facts"]["annual_limit_usd"])],
        ["Inpatient room and board, per day",
         money(clauses["4.2"]["key_facts"]["room_daily_limit_usd"])],
        ["Annual deductible", money(clauses["4.3"]["key_facts"]["deductible_usd"])],
        ["Outpatient sub-limit",
         money(clauses["4.4"]["key_facts"]["outpatient_sublimit_usd"])],
    ]


# region: checks
def check_version(version: str, source: list) -> dict:
    path = ROOT / "workspace" / f"family-health-{version}.pdf"
    loaded = load_wording(path, version)
    attach_tables(path, loaded)
    records = loaded["records"]
    by_id = {record["clause_id"]: record for record in records}
    source_by_id = {clause["clause_id"]: clause for clause in source}
    assert [record["clause_id"] for record in records] == \
        [clause["clause_id"] for clause in source], f"{version}: clause order"
    pages_ok = sum(1 for clause in source
                   if by_id[clause["clause_id"]]["page"] == clause["page_start"]
                   and by_id[clause["clause_id"]]["heading"] == clause["heading"]
                   and by_id[clause["clause_id"]]["section"] == clause["section"])
    limit = source_by_id["4.1"]["key_facts"]["annual_limit_usd"]
    wait = source_by_id["3.2"]["key_facts"]["illness_waiting_days"]
    result = {
        "version": version,
        "pages": loaded["pages"],
        "clauses": f"{len(records)}/{len(source)}",
        "pages_ok": f"{pages_ok}/{len(source)}",
        "limit_ok": f"USD {limit:,}" in by_id["4.1"]["body"],
        "wait_ok": f"{wait} days" in by_id["3.2"]["body"],
        "table_ok": by_id["4.1"]["table"] == expected_table(source_by_id),
        "footnotes": sum(len(record["footnotes"]) for record in records),
        "leakage": sum(1 for record in records
                       if "Northstar Mutual - Family Health" in record["body"]
                       or "Fictional sample wording" in record["body"]),
    }
    assert pages_ok == len(source), f"{version}: page, heading, or section"
    assert result["limit_ok"] and result["wait_ok"], f"{version}: key numbers"
    assert result["table_ok"], f"{version}: table cells"
    assert result["footnotes"] == 2 and result["leakage"] == 0, \
        f"{version}: footnotes or leakage"
    return result
# endregion


def demo() -> str:
    corpus = yaml.safe_load(
        (ROOT / "corpus" / "clauses.yaml").read_text(encoding="utf-8"))
    lines = ["Parse quality check: 5 versions against corpus/clauses.yaml",
             "version  pages  clauses  page+head  limit  wait  table  "
             "footnotes  leakage"]
    totals = {"clauses": 0, "footnotes": 0, "leakage": 0}
    for version in VERSIONS:
        source = [clause for clause in corpus["clauses"]
                  if clause["product"] == "family-health"
                  and clause["version"] == version]
        result = check_version(version, source)
        totals["clauses"] += len(source)
        totals["footnotes"] += result["footnotes"]
        totals["leakage"] += result["leakage"]
        lines.append(
            f"{version}     {result['pages']:<6} {result['clauses']:<8} "
            f"{result['pages_ok']:<10} {'yes' if result['limit_ok'] else 'NO':<6} "
            f"{'yes' if result['wait_ok'] else 'NO':<5} "
            f"{'yes' if result['table_ok'] else 'NO':<6} "
            f"{result['footnotes']:<10} {result['leakage']}")
    lines.append(f"All checks passed: {totals['clauses']} clauses, 5 tables, "
                 f"{totals['footnotes']} footnotes, "
                 f"{totals['leakage']} leaked lines.")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    if os.environ.get("OFFLINE") == "1":
        recording = ROOT / "recordings" / "ch03-check.txt"
        print(recording.read_text(encoding="utf-8"), end="")
    else:
        output = demo()
        print(output, end="")
        if "--record" in sys.argv:
            path = ROOT / "recordings" / "ch03-check.txt"
            path.write_text(output, encoding="utf-8")
            print(f"[recorded to {path.name}]")
