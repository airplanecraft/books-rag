# RAG, Step by Step: example code

Code for the book *RAG, Step by Step* by Eric W, edition 2026-12.

Repository: https://github.com/airplanecraft/books-rag.git

Every output printed in the book comes from a real recorded run of the
code here. All 15 chapters are recorded and runnable, including
Chapter 15, the claims-desk project that assembles them.

## The running example

One example runs through the whole book: Northstar Mutual, a fictional
insurer, and its Family Health policy in five yearly versions
(2022 to 2026, 22 clauses each). The clauses are nearly identical from
year to year, but the waiting period, limits, deductible, and
exclusions change. A system that retrieves the most similar clause can
easily answer from the wrong version: the right answer to the
question, and the wrong amount of money.

So this book builds a RAG system that is version-aware, cited or
refused, and measured. Deterministic filtering by product, version,
and dates runs before semantic ranking is trusted. Every answer cites
the exact product, version, clause, and page, or the system clarifies,
refuses, or hands off to a person. Retrieval and answers are both
measured against a fixed question set, and a change that makes the
scores worse is rolled back.

## The stack

All open source, all local. No paid API key is required for the main
line, and model weights are downloaded once and run on your own
machine.

| Layer | Choice |
|---|---|
| Components | LangChain 1.x |
| Orchestration | LangGraph, for the query workflow only |
| Models | Qwen3-Embedding-0.6B, Qwen3-4B chat via Ollama; Qwen3-Reranker-0.6B optional (Chapter 11, off by default) |
| Vector store | Qdrant in local mode first |
| Parsing | pypdf and pdfplumber |

## Environment

- Python 3.12. The recordings were made with Python 3.12.3, verified
  2026-12-15.
- Chapter 1 needs Python only: no downloads, no key.
- Later chapters state each download size before the command that
  needs it. Pinned versions live in `requirements.txt`; install only
  the subset a chapter README names. The reranker path (Chapter 11)
  is optional and adds about 2.8 GB; the main line never needs it.
- Models are downloaded once and run locally through Ollama: the
  embedding model is 639 MB and the chat model about 2.5 GB. There is
  no per-question API bill.
- Hardware tiers: offline replay on any machine with Python; the main
  line on about 8 GB of memory with no graphics card; advanced
  sections on about 16 GB or more.

## Run it in three steps

```bash
git clone https://github.com/airplanecraft/books-rag.git
cd books-rag
python ch01/wrong_version.py
```

That prints the Chapter 1 demo: a fluent answer from the wrong policy
version, then the same question with a version filter applied before
ranking, answering 60 days with the citation §3.2 · 2023 · p.5.

## Offline mode

Every chapter can replay its recorded output without downloading a
model. Each chapter folder has an `offline.py`:

```bash
python3 ch01/offline.py
python3 ch09/offline.py
```

The recordings live in `recordings/`, and a replay prints the same
output the book prints. Scoring scripts that read saved runs, such as
Chapter 12's `score_harder.py`, also run with no model and reproduce
the printed scorecards. The tests in `tests/` also need no model, but
they do import the pinned packages, so install the subset named in
`requirements.txt` first (skip the optional reranker line):

```bash
for t in tests/test_ch*.py; do python3 "$t"; done
```

## Corpus and gold set

`corpus/clauses.yaml` is the fictional source data: 12 documents,
128 clauses. `python3 corpus/generate_pdfs.py` renders all 12 PDFs;
Chapter 3 renders the five Family Health wordings. The frozen gold
question set is `eval/gold-questions.yaml` (`gold-v1`, 72 questions);
`gold/` explains the freeze and holds the amendments log. The book's
appendix, also kept at [`docs/appendix.md`](docs/appendix.md), prints
the selection summary, the gold labelling rules, and the version and
cost ledger.

## Chapters

| # | Folder | Chapter |
|---|---|---|
| 1 | `ch01/` | Foundations: the whole pipeline on one page |
| 2 | `ch02/` | The corpus: versions first, documents second |
| 3 | `ch03/` | Loading clauses without losing the structure |
| 4 | `ch04/` | Chunking by clause, not by character count |
| 5 | `ch05/` | Embeddings with Qwen, on your own machine |
| 6 | `ch06/` | The vector store: Qdrant with payload filters |
| 7 | `ch07/` | Retrieval that respects the version |
| 8 | `ch08/` | Answering with citations, or refusing |
| 9 | `ch09/` | Dual verification I: measuring retrieval |
| 10 | `ch10/` | Dual verification II: measuring answers |
| 11 | `ch11/` | Hybrid search and reranking, measured |
| 12 | `ch12/` | Harder questions: compare, combine, clarify |
| 13 | `ch13/` | When a new version lands |
| 14 | `ch14/` | Permissions, injection, privacy and cost |
| 15 | `ch15/` | Project: the claims-desk assistant |

Exercise solutions live in `solutions/`, one folder per chapter, and
run offline. Tests that run the solutions live in `tests/`.

## Editions and tags

Repository tags match book editions. Edition 2026-12 is tagged
`v2026.12` when it is published. If a later edition changes a pinned
version, the affected examples are re-recorded.

## Errata and feedback

If your run differs from the book, check the pinned versions first,
then the inputs, then whether a model was involved. Deterministic
code, like Chapter 1, should match the recording exactly. Confirmed
corrections are recorded in [`ERRATA.md`](ERRATA.md). Report a
mismatch through the repository issue tracker, with the command you
ran and the output you got.

## A note on the insurance material

Northstar Mutual, Family Health, and every clause, amount, and date
in this repository are fictional. The code retrieves and cites policy
terms. It does not give insurance or legal advice and does not decide
claims.

## License

MIT. See `LICENSE`. The book text is not part of this repository.
