# Chapter 12: Harder questions: compare, combine, clarify

| File | Listing | What it does | Run |
|---|---|---|---|
| routes.py | 12.1 | Route by years named; two-sided compare pack; guarded combine pack | `python3 ch12/compare_versions.py` |
| packs.py | 12.3 | Rank inside one version; merge packs; grade retrieval | `python3 ch12/compare_versions.py` |
| check.py | 12.2 | Rewrite and sub-question guards; multi-version citation check | `python3 ch12/compare_versions.py` |
| model_calls.py | none | Qwen3-4B split, rewrite, and draft calls | `python3 ch12/compare_versions.py` |
| harder_graph.py | 12.4 | Wire routes and the grade, rewrite, retry loop | `python3 ch12/rewrite_retry.py` |
| nodes.py | none | Graph state and nodes | `python3 ch12/rewrite_retry.py` |
| compare_versions.py | none | One recorded run per route (gold G037, G048, G061) | `python3 ch12/compare_versions.py` |
| rewrite_retry.py | none | Two drills: vague question, then the dog question to the limit | `python3 ch12/rewrite_retry.py` |
| gold_run.py | none | Run all 24 harder gold questions, save every run | `python3 ch12/gold_run.py` |
| score_harder.py, scoring.py | none | Deterministic scorecard from the saved runs | `python3 ch12/score_harder.py` |
| show.py | none | Print one run | `python3 ch12/compare_versions.py` |
| offline.py | none | Replay the four recorded runs, download nothing | `python3 ch12/offline.py` |

Key output: compare answered with both versions cited and a
difference table; clarify ends with no retrieval; the dog drill
refuses after 2 rewrites.

Needs langchain-core 1.9.5, langgraph 1.3.3, and PyYAML 6.0.1
(`python3 -m pip install "langchain-core==1.9.5" "langgraph==1.3.3"
"pyyaml==6.0.1"`) and Ollama serving `qwen3-embedding:0.6b` and a
Qwen3 4B chat model (`ollama pull qwen3:4b`; set `CHAT_MODEL` if
your local name differs). No API key. `score_harder.py` needs no
model. `OFFLINE=1` on a recorded script replays its recording.
Clause vectors come from `../ch05/embeddings.json`. Saved gold runs
are in `results.json`; the 24 questions are in `gold_subset.yaml`.

Exercises for this chapter are at the end of the chapter in the book.
Solutions are in `../solutions/ch12/`.
