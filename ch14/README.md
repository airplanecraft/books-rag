# Chapter 14: Permissions, injection, privacy and cost

| File | Listing | What it does | Run |
|---|---|---|---|
| permission_filter.py | 14.1, 14.2 | Role policy, drill documents, composed permission filter, seven searches | `python3 ch14/permission_filter.py` |
| store_build.py | none | Chapter 6 store rebuilt with the permission payload; search printing | `python3 ch14/permission_filter.py` |
| injection_guard.py | 14.3, 14.4 | Two poisoned samples, instruction scan, defended pack assembly | `python3 ch14/injection_guard.py` |
| guard_support.py | none | Model call, naive undefended run, citation check | `python3 ch14/injection_guard.py` |
| human_review.py | 14.5 | Interrupt graph; two-process approve and refuse drill | `python3 ch14/human_review.py` |
| review_support.py | 14.6 | Intake redaction, state whitelist, snapshot inspection and deletion | `python3 ch14/human_review.py` |
| offline.py | none | Replay the three recorded runs, download nothing | `python3 ch14/offline.py` |
| drill-vectors.json | none | Drill-document and dental-question vectors, embedded once with `qwen3-embedding:0.6b` | data |

Key output: forbidden hits 0 of 10 under the permission filter
(2 of 10 with the version filter alone); both poisoned samples
lead the undefended model to 0 days and never enter the defended
pack; a paused run resumes in a new process, and the checkpoint
file bytes hold none of the invented personal details.

Needs Python 3.12, PyYAML 6.0.1, langchain-qdrant 1.2.0,
qdrant-client 1.15.1, langgraph 1.3.3, and
langgraph-checkpoint-sqlite 3.2.0. The injection run also needs
Ollama serving a Qwen3 4B chat model (`ollama pull qwen3:4b`; set
`CHAT_MODEL` if your local name differs). No API key.
`OFFLINE=1` on a recorded script replays its recording. Clause
vectors come from `../ch05/embeddings.json`.

Exercises for this chapter are at the end of the chapter in the book.
Solutions are in `../solutions/ch14/`.
