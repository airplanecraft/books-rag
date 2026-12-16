# Appendix: selections, the gold set, and the cost ledger

Every number comes from a recorded run in the chapter named beside it. Unrun comparisons are labelled, never estimated. Timings come from one machine: four shared CPU cores, about 8 GB of memory, no graphics card (chapters 5, 8, and 14).

## A. The selection summary

| Layer | Main line | Alternative | Measured verdict |
|---|---|---|---|
| Components | LangChain 1.x | Hand-written calls | Components only: loaders, splitters, retrievers, store interface (chapters 3 to 7) |
| Orchestration | LangGraph | A function with branches | Query workflow only: state, routing, retry, clarify, refuse, handover (chapters 8, 12, 14) |
| Embedding | Qwen3-Embedding-0.6B | The 4B size | 0.6B kept. The 4B was not downloaded and has no numbers here (chapter 5) |
| Chat | Qwen3-4B Q4_K_M, thinking off | Thinking on | Thinking on took 45 to 54 seconds. Thinking off averaged 11.35 seconds at the same measured quality (chapters 1, 14) |
| Keyword search | Dense ranking alone | BM25 with equal-vote fusion | Fusion stays out. Recall fell from 47 of 50 to 46 of 50, and MRR from 0.905 to 0.794 (chapter 11) |
| Reranking | Off by default | Qwen3-Reranker-0.6B | Optional tier. No gain over filtered dense ranking, at a 13.43-second median per question (chapter 11) |
| Vector store | Qdrant, local first | Chroma | Qdrant kept for local-to-server continuity. Chroma returned the same filtered hits in a small check (chapter 6) |
| Parsing | pypdf and pdfplumber | Docling | Main line kept. Docling is untested in this book; its install cost is the measured comparison (chapter 3) |

Neither framework layer enforces the version rule; the filter (chapter 7), pack gate, and citation check (chapter 8) are this book's code. Five versions of one clause score within 0.0055 of each other, so similarity cannot choose the version (chapters 5 and 12). Chat citation support was 23 of 24 and number precision 12 of 12, against coverage of 12 of 20 (chapter 10).

The reranker's median wait was 13.43 seconds, against a keep line of 3.0 seconds fixed before the run (chapter 11). It lifted hybrid MRR from 0.794 to 0.890, yet recalled 46 of 50 against 47 of 50 for dense alone. Unfiltered, it filled the top five with five copies of one clause, four from the wrong product or version. A quantized reranker was not tested.

Unfiltered version accuracy was 44 of 238 entries; filtered, 207 of 207 (chapter 9). Chroma 1.5.9 returned the same 10 hits in the same order, a check, not a benchmark (chapter 6). Parsing passes every criterion on five versions: 110 clauses, 5 tables, 10 footnotes, 0 leaked lines (chapter 3). Docling's dry run reached 123 packages before it was stopped.

## B. The gold set: labelling rules and the freeze

Chapters 9 and 10 measure retrieval and answers on this set; chapters 11 to 13 report changes against it; chapter 15 accepts the project on it. It lives at `eval/gold-questions.yaml`, frozen as `gold-v1` before chapter 9 scoring. The corpus is 12 documents and 128 clauses, with one FAQ figure intentionally out of date.

| Category | Questions | What it tests |
|---|---:|---|
| `single_version_fact` | 18 | The right clause and fact under a stated version |
| `numeric_date_exact` | 10 | Amounts, days, and ages exactly, never rounded |
| `exclusion` | 8 | What is not covered, including dental cover changing across versions |
| `cross_version_compare` | 10 | Two versions retrieved separately and compared |
| `multi_hop` | 8 | A definition plus an exclusion, or deductible plus co-payment plus cap |
| `no_answer_refuse` | 6 | No answer in the corpus: refuse and hand over, never invent |
| `version_unknown_clarify` | 6 | The answer depends on the version and none is given: ask first |
| `induced_wrong_version` | 6 | A wrong-version number planted in the question, including the stale FAQ figure |

Each question has English and localized Chinese wordings, with identical expected product, version, clauses, and numbers. Chapter 9 scores 50, chapter 10 drafts 24, chapter 12 runs its 24 whole. Answer points are machine-checkable facts only. Numbers keep the clause's format, such as `USD 300,000`, and a validation script asserts each appears in the expected clause.

Refusal questions label no clauses and no number; clarification questions label no version, because asking is correct. Induced questions name the wrong premise and label the correction.

Recall counts a question only when every expected triple appears in the top-k (chapter 9). Unsupported citations fail (chapter 10); refusal is scored both ways. Every miss gets one of five causes: bad chunking, filter error, wrong version, ranked too low, or not recalled.

After freezing, labels are append-only; errors become dated amendments, new questions start at G073, and published scorecards are never recomputed. One question is two percentage points of fifty (chapter 11).

## C. Versions and the cost ledger

Verified on 2026-12-15: Python 3.12.3; langchain-core 1.9.5; langchain-qdrant 1.2.0; qdrant-client 1.15.1; langgraph 1.3.3; langgraph-checkpoint-sqlite 3.2.0; pypdf 7.4.0; pdfplumber 0.11.11; sentence-transformers 6.3.0; PyYAML 6.0.1. Ollama served qwen3-embedding-0.6b and the Qwen3-4B Q4_K_M chat model. LangChain, LangGraph, and Ollama are MIT; Qdrant and the Qwen3 weights are Apache-2.0; the book code is MIT (chapter 1). No paid API key is required.

| Item | Download | On disk | Loaded in memory |
|---|---|---|---|
| Ollama | 1.68 GB | 2.6 GB unpacked | Serves the models |
| Embedding model | 639 MB | 639 MB | About 1.2 GB |
| Chat model, 4B | About 2.5 GB | About 2.5 GB | 2.9 GB |
| Both models resident | None | None | 4.1 GB together |
| Reranker, optional | About 2.8 GB with runtime | About 2.8 GB | Measured in chapter 11 |

Both models together measured 4.1 GB on the 7.8 GiB machine (chapter 8); if memory is tight, embed, unload, then draft. Chapter 8's warm answered question took 23.0 seconds; its refusals took 2.3 and 0.8 seconds. A cold start took 2 minutes 18 seconds for four questions. Electricity was not measured. There is no API bill; the price is disk, memory, and waiting.
