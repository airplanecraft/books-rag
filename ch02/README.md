# Chapter 2: The corpus: versions first, documents second

| File | Listing | What it does | Run |
|---|---|---|---|
| corpus_manifest.py | 2.1, 2.2 | Print the 12-document inventory; prove the unique clause key | `python3 ch02/corpus_manifest.py` |
| metadata_schema.py | 2.3, 2.4 | Validate clause metadata; decide which version applies | `python3 ch02/metadata_schema.py` |
| offline.py | none | Replay both recorded runs, download nothing | `python3 ch02/offline.py` |

Key output: `Clauses: 128 total (family-health 110, trip-safe 12, home-guard 6)`.

Needs PyYAML (`python3 -m pip install "pyyaml==6.0.1"`); no API key, no model download.
Corpus source data: `../corpus/clauses.yaml`.

Exercises for this chapter are at the end of the chapter in the book. Solutions are in
`../solutions/ch02/`.
