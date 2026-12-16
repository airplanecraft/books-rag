"""Load a wording PDF into clause records, keeping structure and pages.
Book: Chapter 3, section 3.3
Run: python3 ch03/load_clauses.py
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

import pdfplumber
from pypdf import PdfReader

ROOT = Path(__file__).parent.parent
SECTIONS = {"Definitions", "Eligibility", "Waiting periods", "Benefits",
            "Exclusions", "Additional benefits", "Claims", "Renewal", "General"}
CLAUSE_HEADING = re.compile(r"^Clause (\d+\.\d+) (.+)$")
FOOTER = re.compile(r"^Page \d+ of \d+ - ")
# region: clean
def load_wording(path: Path, version: str) -> dict:
    header = f"Northstar Mutual - Family Health {version} (fictional)"
    reader = PdfReader(str(path))
    records: list = []
    removed = {"header": 0, "footer": 0, "contents": 0}
    raw_lines, section, current = 0, "", None
    for page_number, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        lines = [line.strip() for line in text.splitlines()]
        lines = [line for line in lines if line]
        raw_lines += len(lines)
        kept = []
        for line in lines:
            if line == header:
                removed["header"] += 1
            elif FOOTER.match(line):
                removed["footer"] += 1
            else:
                kept.append(line)
        if kept and kept[0] == "Contents":
            entries = [line for line in kept if CLAUSE_HEADING.match(line)]
            removed["contents"] += len(entries)
            continue
        for line in kept:
            heading = CLAUSE_HEADING.match(line)
            if line in SECTIONS:
                section = line
            elif heading:
                current = {"clause_id": heading.group(1),
                           "heading": heading.group(2),
                           "section": section, "page": page_number,
                           "body_lines": [], "footnotes": [], "table": []}
                records.append(current)
            elif current is not None and line.startswith("* "):
                current["footnotes"].append(line)
            elif current is not None:
                current["body_lines"].append(line)
    return {"pages": len(reader.pages), "raw_lines": raw_lines,
            "removed": removed, "records": records}
# endregion
# region: tables
def attach_tables(path: Path, loaded: dict) -> int:
    table_lines_removed = 0
    with pdfplumber.open(str(path)) as pdf:
        for page_number, page in enumerate(pdf.pages, start=1):
            for table in page.extract_tables():
                on_page = [record for record in loaded["records"]
                           if record["page"] == page_number]
                if not on_page:
                    continue
                on_page[0]["table"] = table
                flat_rows = {" ".join(cell for cell in row if cell)
                             for row in table}
                for record in on_page:
                    before = len(record["body_lines"])
                    record["body_lines"] = [line for line in record["body_lines"]
                                            if line not in flat_rows]
                    table_lines_removed += before - len(record["body_lines"])
    for record in loaded["records"]:
        record["body"] = " ".join(record.pop("body_lines"))
    return table_lines_removed
# endregion
def demo() -> str:
    path = ROOT / "workspace" / "family-health-2024.pdf"
    loaded = load_wording(path, "2024")
    table_lines = attach_tables(path, loaded)
    records = loaded["records"]
    by_id = {record["clause_id"]: record for record in records}
    removed = loaded["removed"]
    leakage = sum(1 for record in records if "Fictional sample wording"
                  in record["body"] or "Family Health 2024" in record["body"])
    lines = [
        f"Loaded workspace/family-health-2024.pdf: {loaded['pages']} pages, {loaded['raw_lines']} raw extracted lines",
        f"Removed page furniture: header {removed['header']}, footer {removed['footer']}, contents entries {removed['contents']}",
        f"Clause records: {len(records)} (Clause {records[0]['clause_id']} p.{records[0]['page']} to Clause {records[-1]['clause_id']} p.{records[-1]['page']})",
        f"Clause 3.2 ({by_id['3.2']['section']}, p.{by_id['3.2']['page']}): {by_id['3.2']['heading']}",
        f"  body starts: {by_id['3.2']['body'][:62]}...",
        f"  waiting period in body: {'60 days' in by_id['3.2']['body']}",
        f"Clause 4.1 ({by_id['4.1']['section']}, p.{by_id['4.1']['page']}): {by_id['4.1']['heading']}",
        f"  table rows kept as cells: {len(by_id['4.1']['table'])} (flat table lines removed from body: {table_lines})",
    ]
    for row in by_id["4.1"]["table"][1:]:
        lines.append(f"    {row[0]} | {row[1]}")
    footnotes = sum(len(record["footnotes"]) for record in records)
    lines += [f"Footnotes kept apart from clause bodies: {footnotes}",
              f"Header or footer text left in clause bodies: {leakage}"]
    return "\n".join(lines) + "\n"

if __name__ == "__main__":
    if os.environ.get("OFFLINE") == "1":
        recording = ROOT / "recordings" / "ch03-load.txt"
        print(recording.read_text(encoding="utf-8"), end="")
    else:
        output = demo()
        print(output, end="")
        if "--record" in sys.argv:
            path = ROOT / "recordings" / "ch03-load.txt"
            path.write_text(output, encoding="utf-8")
            print(f"[recorded to {path.name}]")
