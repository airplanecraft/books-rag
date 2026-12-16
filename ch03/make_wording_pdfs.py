"""Generate example Family Health wording PDFs from the corpus source data.
Book: Chapter 3, section 3.2
Run: python3 ch03/make_wording_pdfs.py
"""

from __future__ import annotations

from pathlib import Path

import yaml
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (PageBreak, Paragraph, SimpleDocTemplate,
                                Spacer, Table, TableStyle)

ROOT = Path(__file__).parent.parent
OUTPUT_DIR = ROOT / "workspace"
VERSIONS = ["2022", "2023", "2024", "2025", "2026"]
TOTAL_PAGES = 13

def style(name: str, font: str, size: int, leading: int, **extra) -> ParagraphStyle:
    return ParagraphStyle(name, fontName=font, fontSize=size, leading=leading, **extra)

STYLES = {
    "title": style("title", "Helvetica-Bold", 22, 28),
    "section": style("section", "Helvetica-Bold", 15, 19, spaceBefore=10, spaceAfter=6),
    "clause": style("clause", "Helvetica-Bold", 12, 15, spaceBefore=10, spaceAfter=4),
    "body": style("body", "Helvetica", 11, 15),
    "small": style("small", "Helvetica", 9, 12),
    "footnote": style("footnote", "Helvetica-Oblique", 9, 12),
}

def money(value: int) -> str:
    return f"USD {value:,}"

def benefits_table(clauses: dict) -> Table:
    rows = [
        ["Benefit", "Limit"],
        ["Annual limit", money(clauses["4.1"]["key_facts"]["annual_limit_usd"])],
        ["Inpatient room and board, per day", money(clauses["4.2"]["key_facts"]["room_daily_limit_usd"])],
        ["Annual deductible", money(clauses["4.3"]["key_facts"]["deductible_usd"])],
        ["Outpatient sub-limit",
         money(clauses["4.4"]["key_facts"]["outpatient_sublimit_usd"])],
    ]
    table_style = TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ])
    return Table(rows, colWidths=[95 * mm, 45 * mm], style=table_style)

def build_pdf(version: str, clauses: list, path: Path) -> None:
    by_id = {clause["clause_id"]: clause for clause in clauses}

    def furniture(canvas, document) -> None:
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.drawString(20 * mm, 287 * mm,
                          f"Northstar Mutual - Family Health {version} (fictional)")
        canvas.drawString(20 * mm, 10 * mm,
                          f"Page {document.page} of {TOTAL_PAGES} - "
                          "Fictional sample wording - not a real policy")
        canvas.restoreState()

    story = [
        Paragraph("Northstar Mutual", STYLES["title"]), Spacer(1, 12),
        Paragraph("Family Health policy wording", STYLES["section"]),
        Paragraph(f"Version {version}, sold from {version}-01-01 to {version}-12-31.", STYLES["body"]), Spacer(1, 12),
        Paragraph("Fictional sample wording - not a real policy. All amounts are invented examples in USD.", STYLES["body"]),
        PageBreak(), Paragraph("Contents", STYLES["section"]),
    ]
    for clause in clauses:
        left = f"Clause {clause['clause_id']} {clause['heading']}"
        story.append(Paragraph(f"{left} {'.' * (58 - len(left))} {clause['page_start']}", STYLES["small"]))
    pages: dict = {}
    for clause in clauses:
        pages.setdefault(clause["page_start"], []).append(clause)
    for page in sorted(pages):
        story.append(PageBreak())
        seen_sections = set()
        for clause in pages[page]:
            if clause["section"] not in seen_sections:
                story.append(Paragraph(clause["section"], STYLES["section"]))
                seen_sections.add(clause["section"])
            story.append(Paragraph(f"Clause {clause['clause_id']} {clause['heading']}", STYLES["clause"]))
            story.append(Paragraph(clause["text"], STYLES["body"]))
            if clause["clause_id"] == "4.1":
                story += [Spacer(1, 8), benefits_table(by_id), Spacer(1, 8),
                          Paragraph("* Amounts in this table are fictional examples. The clause text governs.", STYLES["footnote"])]
            if clause["clause_id"] == "5.4":
                story += [Spacer(1, 8),
                          Paragraph("* Dental terms differ by version. Check Clause 5.4 and any endorsement.", STYLES["footnote"])]
    SimpleDocTemplate(str(path), pagesize=A4, leftMargin=20 * mm,
                      rightMargin=20 * mm, topMargin=22 * mm,
                      bottomMargin=18 * mm).build(
                          story, onFirstPage=furniture, onLaterPages=furniture)

def main() -> None:
    corpus = yaml.safe_load((ROOT / "corpus" / "clauses.yaml").read_text("utf-8"))
    OUTPUT_DIR.mkdir(exist_ok=True)
    for version in VERSIONS:
        clauses = [c for c in corpus["clauses"] if c["product"] == "family-health" and c["version"] == version]
        path = OUTPUT_DIR / f"family-health-{version}.pdf"
        build_pdf(version, clauses, path)
        print(f"wrote workspace/{path.name}: {len(clauses)} clauses, "
              f"{TOTAL_PAGES} pages")
    print("Example PDFs for chapter 3 only. The full 12-document corpus "
          "generator is separate.")

if __name__ == "__main__":
    main()
