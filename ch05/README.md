# Chapter 5: Embeddings with Qwen, on your own machine

| File | Listing | What it does | Run |
|---|---|---|---|
| embed_clauses.py | 5.1, 5.2 | Embed all 132 chunks with Qwen3-Embedding-0.6B via Ollama; write the vector cache | `python3 ch05/embed_clauses.py` |
| nearest_neighbours.py | 5.3 | Rank chunks against English and Chinese questions; measure the version trap | `python3 ch05/nearest_neighbours.py` |
| offline.py | none | Replay both recorded runs, download nothing | `python3 ch05/offline.py` |
| embeddings.json | none | Vector cache: 132 chunks × 1,024 numbers, with text and metadata | loaded by chapter 6 |
| query-vectors.json | none | The chapter's four recorded question vectors, for offline replay | loaded by the solutions |

Key output: the five Family Health Clause 3.2 versions score 0.6816 to
0.6871 for the English waiting-period question, a spread of 0.0055, and
the top hit overall is Home Guard's flood waiting period. Similarity
found the clause family; it cannot pick the product or the version.

Needs Ollama running locally with the model pulled once
(`ollama pull qwen3-embedding:0.6b`, 639 MB), plus
`python3 -m pip install "langchain-core==1.9.5" "pyyaml==6.0.1"`.
No API key. `OFFLINE=1` on either script replays its recording instead
of running, and needs neither Ollama nor the packages. Corpus source
data: `../corpus/clauses.yaml`.

## The vector cache format

`embeddings.json` is one compact JSON object, written by
`embed_clauses.py` and shipped so chapter 6 can start without the
model:

- `model`: the embedding model name, `qwen3-embedding:0.6b`. Vectors
  from a different model must never be mixed into this file.
- `dimension`: numbers per vector, 1024.
- `instruction`: the exact query-side prefix used in this chapter.
  Documents were embedded with no prefix.
- `chunks`: one entry per chunk, each with `text` (heading line plus
  clause text, as chapter 4 built it), `metadata` (product, version,
  clause number, and the other chapter 2 labels), and `vector`
  (1,024 numbers, rounded to 6 decimals).

The file is 1,357,509 bytes for 132 chunks. JSON is readable and needs
no extra package; chapter 6 loads it into Qdrant, which stores the
vectors in its own format. `query-vectors.json` has the same shape for
questions: `model`, `instruction`, and `queries` with `name`, `text`,
and `vector` each. Re-running `embed_clauses.py` rewrites the cache;
re-running `nearest_neighbours.py` rewrites the query vectors.

Exercises for this chapter are at the end of the chapter in the book.
Solutions are in `../solutions/ch05/` and run from the cache alone,
with no model download.
