# Chapter 8: Answering with citations, or refusing — and the graph that wires it

| File | Listing | What it does | Run |
|---|---|---|---|
| evidence_pack.py | 8.1 | Filter first, rank inside the version, admit wording clauses only | `python3 ch08/answer_graph.py` |
| chat_model.py | 8.2, 8.3 | Qwen3-4B through Ollama (`think` false); structured draft answer | `python3 ch08/answer_graph.py` |
| nodes.py | 8.4, 8.5 | Graph state and the six nodes | `python3 ch08/answer_graph.py` |
| answer_graph.py | 8.6 | Wire the nodes with conditional edges; four recorded questions | `python3 ch08/answer_graph.py` |
| verify_citations.py | 8.7, 8.8 | Machine-check citations; one good answer, seven caught or refused | `python3 ch08/verify_citations.py` |
| offline.py | none | Replay both recorded runs, download nothing | `python3 ch08/offline.py` |

Key output: `Route: answered. Citation check passed.` with the 2024
waiting period cited to clause 3.2, page 5; the other three questions
ask or refuse.

Needs langchain-core 1.9.5 and langgraph 1.3.3
(`python3 -m pip install "langchain-core==1.9.5" "langgraph==1.3.3"`)
and Ollama serving `qwen3-embedding:0.6b` and a Qwen3 4B chat model
(`ollama pull qwen3:4b`; set `CHAT_MODEL` if your local name differs).
No API key. `verify_citations.py` needs no model and no network.
`OFFLINE=1` on either recorded script replays its recording instead
of running. Clause vectors come from `../ch05/embeddings.json`.

Exercises for this chapter are at the end of the chapter in the book.
Solutions are in `../solutions/ch08/`.
