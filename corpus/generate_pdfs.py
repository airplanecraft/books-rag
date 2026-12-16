"""Generate all 12 fictional corpus PDFs from corpus/clauses.yaml.
Book: Chapter 3, section 3.2
Run: python3 corpus/generate_pdfs.py [--out DIR]
"""

# Needs reportlab and PyYAML at the pinned versions. The rendering is
# an example; the labels in clauses.yaml are the authority.

from __future__ import annotations

import argparse
from pathlib import Path

import yaml
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer

ROOT = Path(__file__).parent.parent
FICTIONAL = "Fictional sample wording - not a real policy"
NAMES = {"family-health": "Family Health", "trip-safe": "Trip Safe",
         "home-guard": "Home Guard"}


def style(font: str, size: int, leading: int) -> ParagraphStyle:
    return ParagraphStyle(font + str(size), fontName=font, fontSize=size,
                          leading=leading)


TITLE = style("Helvetica-Bold", 22, 28)
SECTION = style("Helvetica-Bold", 15, 19)
CLAUSE = style("Helvetica-Bold", 12, 15)
BODY = style("Helvetica", 11, 15)
SMALL = style("Helvetica", 9, 12)


def build(path: Path, label: str, story: list) -> None:
    def draw(canvas, document) -> None:
        canvas.saveState()
        canvas.setFont("Helvetica", 8)
        canvas.drawString(20 * mm, 287 * mm,
                          f"Northstar Mutual - {label} (fictional)")
        canvas.drawString(20 * mm, 10 * mm,
                          f"Page {document.page} - {FICTIONAL}")
        canvas.restoreState()

    SimpleDocTemplate(str(path), pagesize=A4, leftMargin=20 * mm,
                      rightMargin=20 * mm, topMargin=22 * mm,
                      bottomMargin=18 * mm).build(
                          story, onFirstPage=draw, onLaterPages=draw)


def head(title: str, when: str) -> list:
    return [Paragraph("Northstar Mutual", TITLE), Spacer(1, 12),
            Paragraph(title, SECTION), Paragraph(when, BODY), Spacer(1, 12),
            Paragraph(f"{FICTIONAL}. All amounts are invented examples "
                      "in USD.", BODY)]


def wording_story(doc: dict, clauses: list) -> list:
    story = head(f"{NAMES[doc['product']]} policy wording",
                 f"Version {doc['version']}, effective "
                 f"{doc['effective_from']} to {doc['effective_to']}.")
    story += [PageBreak(), Paragraph("Contents", SECTION)]
    for clause in clauses:
        left = f"Clause {clause['clause_id']} {clause['heading']}"
        story.append(Paragraph(
            f"{left} {'.' * max(3, 58 - len(left))} {clause['page_start']}",
            SMALL))
    pages: dict = {}
    for clause in clauses:
        pages.setdefault(clause["page_start"], []).append(clause)
    for page in sorted(pages):
        story.append(PageBreak())
        seen = set()
        for clause in pages[page]:
            if clause["section"] not in seen:
                story += [Paragraph(clause["section"], SECTION), Spacer(1, 6)]
                seen.add(clause["section"])
            story.append(Paragraph(
                f"Clause {clause['clause_id']} {clause['heading']}", CLAUSE))
            story += [Paragraph(clause["text"], BODY), Spacer(1, 8)]
    return story


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", type=Path,
                        default=ROOT / "workspace" / "corpus-pdfs")
    args = parser.parse_args()
    corpus = yaml.safe_load((ROOT / "corpus" / "clauses.yaml").read_text("utf-8"))
    supporting = {s["source_file"]: s for s in corpus["supporting_documents"]}
    args.out.mkdir(parents=True, exist_ok=True)
    total = 0
    for doc in corpus["documents"]:
        path = args.out / doc["source_file"]
        label = (f"{NAMES[doc['product']]} {doc['version']} "
                 f"{doc['doc_type'].replace('_', ' ')}")
        if doc["doc_type"] == "policy_wording":
            clauses = [c for c in corpus["clauses"]
                       if c["product"] == doc["product"]
                       and str(c["version"]) == str(doc["version"])]
            build(path, label, wording_story(doc, clauses))
            total += len(clauses)
            print(f"wrote {path}: {len(clauses)} clauses")
        else:
            sup = supporting[doc["source_file"]]
            story = head(sup["doc_id"].replace("-", " ").title(),
                         f"Effective {doc['effective_from']} to "
                         f"{doc['effective_to']}.")
            story += [Spacer(1, 12), Paragraph(sup["text"], BODY)]
            build(path, label, story)
            print(f"wrote {path}: supporting document")
    print(f"12 documents, {total} clauses. {FICTIONAL}.")


if __name__ == "__main__":
    main()
