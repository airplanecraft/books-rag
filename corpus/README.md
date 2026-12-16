# Corpus

The fictional policy corpus used throughout the book. `clauses.yaml` is the
source data: Family Health in five versions (2022-2026, 22 clauses each),
Trip Safe (two versions), Home Guard (one version), two endorsements, a
product brochure, and an FAQ: 12 documents, 128 clauses. Chapter 3 generates the five Family Health wording PDFs from this
file (`ch03/make_wording_pdfs.py`). To render all 12 documents,
including Trip Safe, Home Guard, the endorsements, the brochure, and
the FAQ, run:

```bash
python3 corpus/generate_pdfs.py
```

That writes the PDFs to `workspace/corpus-pdfs/` (use `--out DIR` for
another folder) and needs reportlab and PyYAML at the pinned versions
in `requirements.txt`. The rendering is an example: the labels in
`clauses.yaml` are the authority the book's checks use.

Everything is invented for the book: no real insurer wording, no real
customer data. One FAQ figure is intentionally out of date, to teach what
happens when sources conflict: the policy wording wins.
