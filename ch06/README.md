# Chapter 6: The vector store: Qdrant with payload filters

| File | Listing | What it does | Run |
|---|---|---|---|
| build_index.py | 6.1, 6.2 | Store 132 clause chunks with vectors and payload in Qdrant local mode | `python3 ch06/build_index.py` |
| filtered_search.py | 6.3, 6.4 | Same question with no filter, version filter, and date filter; wrong-version counts | `python3 ch06/filtered_search.py` |
| offline.py | none | Replay both recorded runs, download nothing | `python3 ch06/offline.py` |
| (chapter 5 cache) | none | `../ch05/embeddings.json` and `../ch05/query-vectors.json`, read by both scripts | data from chapter 5 |

Key output: `wrong-version clause hits: 0 of 10` with the filter first.

Needs PyYAML, langchain-qdrant, and qdrant-client
(`python3 -m pip install "pyyaml==6.0.1" "langchain-qdrant==1.2.0" "qdrant-client==1.15.1"`);
no API key, no model download, no server. The store is built under
`../workspace/qdrant-clauses`. `OFFLINE=1` on either script replays its
recording instead of running. Corpus source data: `../corpus/clauses.yaml`.

Exercises for this chapter are at the end of the chapter in the book. Solutions
are in `../solutions/ch06/`.
