# Chapter 9: Dual verification I: measuring retrieval

| File | Listing | What it does | Run |
|---|---|---|---|
| score_retrieval.py | none | The first scorecard: recall@k, MRR, version and clause accuracy, failure classes | `python3 ch09/score_retrieval.py` |
| gold_data.py | 9.1 | Load the frozen gold set and cached vectors; pool filter and cosine ranking | imported by score_retrieval.py |
| measures.py | 9.2, 9.3 | The measures and the five-class failure classifier | imported by score_retrieval.py |
| query-vectors.json | none | Cached vectors for all 72 gold questions | data, embedded with chapter 5's model |
| offline.py | none | Replay the recorded run, download nothing | `python3 ch09/offline.py` |

Key output: with the version filter, strict recall@5 is 47/50 and
version accuracy is 207/207; without it, recall@5 is 37/50 and
version accuracy is 44/238.

The frozen question set is `../eval/gold-questions.yaml` (gold-v1,
72 questions). Scoring needs Python 3.12 and PyYAML 6.0.1
(`python3 -m pip install "pyyaml==6.0.1"`) and reuses chapter 5's
cached chunk vectors, so it downloads no model and needs no API
key. Delete `query-vectors.json` and the script embeds the
questions again through Ollama (`ollama pull qwen3-embedding:0.6b`,
about 639 MB). `OFFLINE=1` replays the recording instead of
running. Corpus source data: `../corpus/clauses.yaml`.

Exercises for this chapter are at the end of the chapter in the
book. Solutions are in `../solutions/ch09/`.
