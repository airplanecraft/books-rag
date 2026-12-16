# Chapter 7: Retrieval that respects the version

| File | Listing | What it does | Run |
|---|---|---|---|
| parse_question.py | 7.1, 7.2, 7.3 | Read product, version, and dates from a question; rules first, Qwen3-4B as a scored comparison | `python3 ch07/parse_question.py` |
| version_retriever.py | 7.4, 7.5 | Version-aware retriever over Qdrant; top-k, score threshold, and MMR measured on twelve fixed questions | `python3 ch07/version_retriever.py` |
| query-vectors.json | none | Cached vectors for the twelve fixed questions (G001–G012) with expected product, version, and clause | data, embedded with chapter 5's model |
| offline.py | none | Replay both recorded runs, download nothing | `python3 ch07/offline.py` |

Key output: the version filter returns zero wrong-version clause hits
at every top-k, and a missing version asks back instead of guessing.

`parse_question.py` needs PyYAML; its model comparison needs Ollama
serving Qwen3-4B (`ollama pull qwen3:4b`, about 2.5 GB; set
`CHAT_MODEL` to use another local name). Without Ollama the rules still
run and the script says how to start it. `version_retriever.py` needs
PyYAML, langchain-qdrant, and qdrant-client
(`python3 -m pip install "pyyaml==6.0.1" "langchain-qdrant==1.2.0" "qdrant-client==1.15.1"`);
it reuses chapter 5's cached chunk vectors and builds its store under
`../workspace/qdrant-ch07`. No API key anywhere. `OFFLINE=1` on either
script replays its recording instead of running. Corpus source data:
`../corpus/clauses.yaml`.

Exercises for this chapter are at the end of the chapter in the book.
Solutions are in `../solutions/ch07/`.
