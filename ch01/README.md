# Chapter 1: Foundations: the whole pipeline on one page

| File | Listing | What it does | Run |
|---|---|---|---|
| common.py | 1.1 | The clause record and the word-counting score | `python ch01/common.py` |
| common.py | 1.2 | Filter by product and version first, then rank | `python ch01/common.py` |
| wrong_version.py | 1.3 | Two versions of Clause 3.2, and the question | `python ch01/wrong_version.py` |
| common.py | 1.4 | The answer stand-in, with its refusal paths | `python ch01/common.py` |
| offline.py | none | Replay the recorded run, download nothing | `python ch01/offline.py` |

Key output: without a product and version filter the demo answers
30 days from the 2025 clause. With product `family-health` and
version `2023` it answers 60 days, cited to §3.2 · 2023 · p.5. With
a mistyped version (`2032`) the pool is empty and it refuses instead
of crashing. The full recording is in
`../recordings/ch01-wrong-version.txt` and matches a fresh run byte
for byte; `offline.py` replays it.

No downloads and no API key in this chapter. You need Python 3.12
only.

Exercises are at the end of Chapter 1 in the book. Solutions are in
`../solutions/ch01/`: `ex1_2025_question.py`,
`ex2_three_versions.py`, and `ex3_both_versions.py` (the third adds
fault injection: a mistyped version and a wrong product).
