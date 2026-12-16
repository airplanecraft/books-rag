"""Embed every clause chunk with Qwen, on your own machine.
Book: Chapter 5, section 5.2
Run: python3 ch05/embed_clauses.py
"""
import os, sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
RECORDING = ROOT / "recordings" / "ch05-embed-clauses.txt"
CACHE = Path(__file__).parent / "embeddings.json"
if __name__ == "__main__" and os.environ.get("OFFLINE") == "1":
    print(RECORDING.read_text(encoding="utf-8"), end=""); sys.exit(0)

import json, math, urllib.error, urllib.request
import yaml
from langchain_core.embeddings import Embeddings

MODEL = "qwen3-embedding:0.6b"
HOST = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")
INSTRUCTION = ("Instruct: Given a question about insurance policy terms, "
               "retrieve the clause that answers it\nQuery: ")
METADATA_FIELDS = ("product", "version", "clause_id", "section", "heading",
                   "doc_type", "authority", "status", "page_start",
                   "page_end", "source_file")


# region: embedder
class QwenEmbeddings(Embeddings):
    """Qwen3-Embedding-0.6B through Ollama, behind LangChain's interface.

    Documents are embedded as they are. A query gets the instruction
    prefix, which tells the model what kind of match we want. The
    prefix is part of the query text the model reads; it is never
    added to a clause.
    """

    def _embed(self, texts: list[str]) -> list[list[float]]:
        body = json.dumps({"model": MODEL, "input": texts}).encode()
        request = urllib.request.Request(
            HOST + "/api/embed", data=body,
            headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(request, timeout=600) as reply:
                return json.load(reply)["embeddings"]
        except urllib.error.URLError as error:
            raise SystemExit(
                f"Cannot reach Ollama at {HOST} ({error}). Start Ollama, "
                f"then run: ollama pull {MODEL}") from error

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        vectors = []
        for start in range(0, len(texts), 16):  # small batches, low memory
            vectors += self._embed(texts[start:start + 16])
        return vectors

    def embed_query(self, text: str) -> list[float]:
        return self._embed([INSTRUCTION + text])[0]
# endregion


# region: chunks-and-cache
def clause_chunks(corpus: dict) -> list[dict]:
    """The chapter 4 chunks again: heading line, clause text, labels."""
    chunks = [{"text": f"Clause {c['clause_id']} {c['heading']}\n{c['text']}",
               "metadata": {f: c[f] for f in METADATA_FIELDS}}
              for c in corpus["clauses"]]
    fields = ("doc_id", "doc_type", "product", "authority", "status",
              "applies_to_versions", "requires_purchase", "source_file")
    chunks += [{"text": d["text"],
                "metadata": {f: d[f] for f in fields}}
               for d in corpus["supporting_documents"]]
    return chunks


def write_cache(chunks: list[dict], vectors: list[list[float]]) -> int:
    """One JSON file chapter 6 can load without the model."""
    entries = [{"text": chunk["text"], "metadata": chunk["metadata"],
                "vector": [round(value, 6) for value in vector]}
               for chunk, vector in zip(chunks, vectors)]
    cache = {"model": MODEL, "dimension": len(vectors[0]),
             "instruction": INSTRUCTION, "chunks": entries}
    CACHE.write_text(json.dumps(cache, ensure_ascii=False,
                                separators=(",", ":")), encoding="utf-8")
    return CACHE.stat().st_size
# endregion


def demo() -> str:
    corpus = yaml.safe_load(
        (ROOT / "corpus" / "clauses.yaml").read_text(encoding="utf-8"))
    chunks = clause_chunks(corpus)
    vectors = QwenEmbeddings().embed_documents(
        [chunk["text"] for chunk in chunks])
    cache_bytes = write_cache(chunks, vectors)
    first, meta = vectors[0], chunks[0]["metadata"]
    norm = math.sqrt(sum(value * value for value in first))
    shown = ", ".join(f"{value:.4f}" for value in first[:5])
    dimension = len(first)
    return f"""Model: {MODEL} (Ollama, on this machine, no API key)
Chunks embedded: {len(chunks)} (128 clauses + 4 supporting documents)
Dimension: {dimension} numbers per chunk
First chunk: {meta['product']}/{meta['version']}/{meta['clause_id']}
  first five numbers: [{shown}, ...]
  vector length: {norm:.4f}
Cache written: ch05/embeddings.json ({cache_bytes:,} bytes)
Raw storage as float32: {len(chunks)} x {dimension} x 4 bytes
  = {len(chunks) * dimension * 4:,} bytes for this corpus
  = {100_000 * dimension * 4 / 1_000_000:.1f} MB for 100,000 chunks
Chapter 6 loads the cache. It does not need the model.
"""


if __name__ == "__main__":
    output = demo(); print(output, end="")
    if "--record" in sys.argv:
        RECORDING.write_text(output, encoding="utf-8")
        print(f"[recorded to {RECORDING.name}]")
