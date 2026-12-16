# Chapter 3: Loading clauses without losing the structure

| File | Listing | What it does | Run |
|---|---|---|---|
| make_wording_pdfs.py | none | Generate five example Family Health PDFs into `workspace/` | `python3 ch03/make_wording_pdfs.py` |
| load_clauses.py | 3.1, 3.2 | Clean page furniture; build clause records with pages and table cells | `python3 ch03/load_clauses.py` |
| check_parse.py | 3.3 | Check all five versions against `corpus/clauses.yaml` | `python3 ch03/check_parse.py` |
| offline.py | none | Replay both recorded runs, download nothing | `python3 ch03/offline.py` |

Key output: `All checks passed: 110 clauses, 5 tables, 10 footnotes, 0 leaked lines.`

Needs pypdf, pdfplumber, reportlab, and PyYAML at the recorded versions
(see the chapter); no API key, no model download. Run the generator first:
the loader reads `workspace/family-health-2024.pdf`. With `OFFLINE=1`,
`load_clauses.py` and `check_parse.py` replay `../recordings/` instead.
Corpus source data: `../corpus/clauses.yaml`.

Exercises for this chapter are at the end of the chapter in the book. Solutions are in
`../solutions/ch03/`.
