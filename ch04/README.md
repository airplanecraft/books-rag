# Chapter 4: Chunking by clause, not by character count

| File | Listing | What it does | Run |
|---|---|---|---|
| chunk_by_clause.py | 4.1, 4.2 | One chunk per clause with metadata; parent-clause split for a long clause | `python3 ch04/chunk_by_clause.py` |
| compare_chunking.py | 4.3, 4.4, 4.5 | Measure fixed and recursive blind cutting against clause chunks | `python3 ch04/compare_chunking.py` |
| offline.py | none | Replay both recorded runs, download nothing | `python3 ch04/offline.py` |

Key output: `fixed 500, overlap 0` keeps 32 of 128 clauses intact;
clause chunks keep 128 of 128.

Needs PyYAML (`python3 -m pip install "pyyaml==6.0.1"`); no API key, no model
download. `OFFLINE=1` on either script replays its recording instead of
running. Corpus source data: `../corpus/clauses.yaml`.

Exercises for this chapter are at the end of the chapter in the book. Solutions
are in `../solutions/ch04/`.
