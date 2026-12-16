# Chapter 10: Dual verification II: measuring answers

| File | Listing | What it does | Run |
|---|---|---|---|
| record_answers.py | 10.1 | Run the chapter 8 system on 36 gold questions; save `answers.json` | `python3 ch10/record_answers.py` |
| answer_system.py | none | Chapter 8's pack and draft steps, unchanged, as the system measured | `python3 ch10/record_answers.py` |
| check.py | none | Chapter 8's citation machine check, carried over | `python3 ch10/check_citations.py` |
| scoring.py | 10.2 | Citation verdicts and the scorecard measures | `python3 ch10/score_answers.py` |
| check_citations.py | none | One verdict per citation in the recorded answers | `python3 ch10/check_citations.py` |
| score_answers.py | 10.3 | The answer-layer scorecard, baseline, and regression gate | `python3 ch10/score_answers.py` |
| judge_answers.py | 10.4 | A model judges a sample of answers; compared with the machine check | `python3 ch10/judge_answers.py` |
| offline.py | none | Replay the four recorded runs, download nothing | `python3 ch10/offline.py` |

Data files: `gold_subset.yaml` (36 gold questions, first N per category),
`answers.json` (every recorded answer with its pack), `baseline.json`
(the gated measures), `judge.json` (the judging sample).

Key output: the scorecard in `score_answers.py`, with citation support,
number precision and coverage, version declaration, refusal, and
clarification as counts with denominators.

Recording needs Ollama serving `qwen3-embedding:0.6b` and a Qwen3 4B
chat model (`ollama pull qwen3:4b`; set `CHAT_MODEL` if your local name
differs) plus PyYAML. Scoring needs no model and no network: it reads
`answers.json`. No API key. `OFFLINE=1` on any recorded script replays
its recording instead of running. Clause vectors come from
`../ch05/embeddings.json`; clause pages from `../corpus/clauses.yaml`.

Exercises for this chapter are at the end of the chapter in the book.
Solutions are in `../solutions/ch10/`.
