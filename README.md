# RAG, Step by Step — example code

**Build a version-aware insurance assistant in Python with LangChain, LangGraph, Qwen embeddings and Qdrant — every answer cited to the exact policy clause and version, or refused.**

This repository holds the runnable example code for the book *RAG, Step by Step* by Eric W. Every output printed in the book comes from a real recorded run of the code here.

> **Status: work in progress.** The book is being written chapter by chapter, and code lands here as each chapter is recorded. Chapter folders that only contain a README are placeholders, not missing files.

## The running example

One example runs through the whole book: **Northstar Mutual**, a fictional insurer, and its **Family Health** policy in five yearly versions (2022–2026, 22 clauses each). The clauses are nearly identical from year to year — but the waiting period, limits, deductible, and exclusions change. A system that retrieves the *most similar* clause can easily answer from the wrong version: the right answer to the question, and the wrong amount of money.

So this book builds a RAG system that is **version-aware**, **cited or refused**, and **measured**:

- deterministic metadata filtering (product + version + effective dates) before semantic ranking is trusted;
- every answer cites the exact product, version, clause, and page — or the system clarifies, refuses, or hands off to a human;
- **dual verification**: retrieval is measured against a gold set (recall@k, MRR, version accuracy, clause accuracy), and answers are measured for citation support, exact numbers/dates, and refusal accuracy. Optimizations must prove their gain on the same gold set or be rolled back.

## The stack (all open source, all local)

| Layer | Choice |
|---|---|
| Components | LangChain 1.x (embeddings, vector store, retriever, chat model, structured output) |
| Orchestration | LangGraph (state, conditional routing, clarify/refuse/human handoff, SQLite checkpoints) |
| Models | Qwen3-Embedding-0.6B, Qwen3-Reranker-0.6B, Qwen3-4B chat (Q4_K_M) via Ollama |
| Vector store | Qdrant (local mode first; Chroma as a lighter comparison) |
| Parsing | pypdf + pdfplumber (Docling as an advanced comparison) |

No paid API key is required for the mainline. Model weights are downloaded once and run on your own machine.

## Hardware tiers

- **Offline replay** — follow every example from the recordings in [`recordings/`](recordings/) without downloading models.
- **Mainline** — an ordinary laptop, about 8 GB RAM, no GPU.
- **Advanced** — about 16 GB RAM, for larger models and optional comparisons.

Exact download sizes, memory use, and timings are measured during recording and stated in the book and in each chapter folder — not estimated.

## Chapters

| # | Chapter |
|---|---|
| 1 | [Foundations: the whole pipeline on one page](ch01-foundations/) |
| 2 | [The corpus: versions first, documents second](ch02-corpus/) |
| 3 | [Loading clauses without losing the structure](ch03-loading/) |
| 4 | [Chunking by clause, not by character count](ch04-chunking/) |
| 5 | [Embeddings with Qwen, on your own machine](ch05-embeddings/) |
| 6 | [The vector store: Qdrant with payload filters](ch06-vector-store/) |
| 7 | [Retrieval that respects the version](ch07-retrieval/) |
| 8 | [Answering with citations, or refusing — and the graph that wires it](ch08-answering/) |
| 9 | [Dual verification I: measuring retrieval](ch09-measuring-retrieval/) |
| 10 | [Dual verification II: measuring answers](ch10-measuring-answers/) |
| 11 | [Hybrid search and reranking, measured](ch11-hybrid-reranking/) |
| 12 | [Harder questions: compare, combine, clarify](ch12-harder-questions/) |
| 13 | [When a new version lands: updates without breaking the past](ch13-new-version/) |
| 14 | [Permissions, injection, privacy and cost](ch14-permissions-privacy-cost/) |
| 15 | [Project: the claims-desk assistant](ch15-project/) |

Supporting folders: [`corpus/`](corpus/) (the fictional policy documents), [`gold/`](gold/) (the gold question set), [`recordings/`](recordings/) (offline replay).

## A note on the insurance material

Northstar Mutual, Family Health, Trip Safe, and Home Guard are **fictional**. Every clause, amount, and date in the corpus was invented for this book; no real insurer's wording and no real customer data is used. The system built here retrieves and cites policy terms — it does not give insurance or legal advice and does not decide claims.

## License

Code in this repository is released under the MIT License (see [LICENSE](LICENSE)). The book text is not part of this repository.
