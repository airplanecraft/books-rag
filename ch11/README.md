# Chapter 11: Hybrid search and reranking, measured

| File | Listing | What it does | Run |
|---|---|---|---|
| hybrid_search.py | 11.1, 11.2 | BM25 keyword ranking beside dense ranking, reciprocal rank fusion, the scorecard through the hybrid column | `python3 ch11/hybrid_search.py` |
| rerank.py | 11.4 | Re-order the hybrid top-10, version machine check, stage funnel, unfiltered contrast | `python3 ch11/rerank.py` |
| rerank_model.py | 11.3 | Load Qwen3-Reranker-0.6B, score question/clause pairs, build the score cache | imported by rerank.py |
| data.py | none | Load the frozen gold set and cached vectors; pool filter and cosine ranking | imported by both scripts |
| measures.py | none | Chapter 9's measures and the printed scorecard tables | imported by both scripts |
| rerank-scores.json | none | Cached rerank scores and latencies for the 50 scored questions | data, recorded with the reranker model |
| offline.py | none | Replay both recorded runs, download nothing | `python3 ch11/offline.py` |

Key output: equal-vote fusion recalls 46/50 against the dense
baseline of 47/50, with MRR 0.794 against 0.905. Reranking
lifts MRR to 0.890 at a median 13.43 s per question on the
recording machine, and recall stays at 46/50. Both additions
stay in the optional tier.

The hybrid run needs Python 3.12 and PyYAML 6.0.1
(`python3 -m pip install "pyyaml==6.0.1"`), reuses cached
vectors, and downloads no model. The rerank run reads
`rerank-scores.json` when present and also needs no model.
Delete the cache and it loads Qwen3-Reranker-0.6B through
sentence-transformers 6.3.0 on CPU (about 2.8 GB with its
runtime, downloaded once), probes BF16 against fp32, and scores
every question again. `OFFLINE=1` on either script replays its
recording instead of running. No API key is needed anywhere.

Exercises for this chapter are at the end of the chapter in the
book. Solutions are in `../solutions/ch11/`.
