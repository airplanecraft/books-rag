# Chapter 15: Project: the claims-desk assistant

| File | Listing | What it does | Run |
|---|---|---|---|
| claims_desk.py | none | Five recorded scenarios, pause and resume across processes | `python3 ch15/claims_desk.py` |
| desk_graph.py | 15.1 | The whole online line wired as one graph | `python3 ch15/claims_desk.py` |
| desk_nodes.py | 15.2 | State whitelist, parse, clarify interrupt | `python3 ch15/claims_desk.py` |
| desk_retrieve.py | none | Compare sides, combine split, retry query | `python3 ch15/claims_desk.py` |
| desk_retrieval.py | 15.3 | Permission plus version pool test, dense ranking | `python3 ch15/claims_desk.py` |
| desk_pack.py | none | Pack assembly, merge, retrieval grade | `python3 ch15/claims_desk.py` |
| desk_switches.py | 15.4 | Hybrid and rerank switches, off by default | `python3 ch15/claims_desk.py` |
| desk_model.py | none | Split, rewrite, draft with the fixed shape | `python3 ch15/claims_desk.py` |
| desk_guards.py | none | Redaction, claim phrases, scan, rewrite guards | `python3 ch15/claims_desk.py` |
| desk_check.py | 15.5 | Version-field repair, then the citation check | `python3 ch15/claims_desk.py` |
| desk_endings.py | 15.6 | Grade, rewrite, verify, human review, refuse | `python3 ch15/claims_desk.py` |
| desk_show.py | none | Print path, pack, repairs, ending | `python3 ch15/claims_desk.py` |
| acceptance.py | 15.7 | Retrieval scorecard, gate, failure regression | `python3 ch15/acceptance.py` |
| acceptance_run.py | none | Answer subset run and scoring | `python3 ch15/acceptance.py` |
| acceptance_support.py | none | Chapter 9 measures over cached vectors | `python3 ch15/acceptance.py` |
| answer_measures.py | none | Chapter 10 measures over graph records | `python3 ch15/acceptance.py` |
| offline.py | none | Replay both recorded runs, download nothing | `python3 ch15/offline.py` |
| gold_subset.yaml | none | Chapter 10's 36-question subset, copied unchanged | data |
| baseline.json | none | Chapter 10's gated baseline, copied unchanged | data |
| acceptance-results.json | none | Saved acceptance records, scored from file | data |

Key output: retrieval acceptance matches chapter 9 line for line
(recall@5 47/50, MRR 0.905, version accuracy 207/207); the answer
subset and gate print beside chapter 10's column; chapter 10's
version-field faults repair and pass, with the claim-decision
draft routed to a person. The assistant reports clause facts; it
does not decide claims.

Needs Python 3.12, PyYAML 6.0.1, langchain-core 1.9.5,
langgraph 1.3.3, and langgraph-checkpoint-sqlite 3.2.0, plus
Ollama serving `qwen3-embedding:0.6b` and a Qwen3 4B chat model
(`ollama pull qwen3:4b`; set `CHAT_MODEL` if your local name
differs). No API key. `OFFLINE=1` on a recorded script replays
its recording. Clause vectors come from `../ch05/embeddings.json`
and question vectors from `../ch09/query-vectors.json`, as data.

Exercises for this chapter are at the end of the chapter in the
book. Solutions are in `../solutions/ch15/`.
