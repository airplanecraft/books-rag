"""Build the Qdrant vector store: clause chunks, vectors, payload labels.
Book: Chapter 6, section 6.2
Run: python3 ch06/build_index.py
"""
from __future__ import annotations
import json, os, sys
from collections import Counter
from pathlib import Path

import yaml

ROOT = Path(__file__).parent.parent
RECORDING = ROOT / "recordings" / "ch06-build-index.txt"
STORE_PATH = ROOT / "workspace" / "qdrant-clauses"
COLLECTION = "clauses"
CLAUSE_FIELDS = ("product", "version", "clause_id", "section", "heading",
                 "doc_type", "authority", "status", "effective_from_int",
                 "effective_to_int", "page_start", "source_file")
def load_corpus() -> dict:
    return yaml.safe_load((ROOT / "corpus" / "clauses.yaml").read_text(encoding="utf-8"))
def load_vectors() -> dict:
    """Chapter 5's cached vectors: chunk vectors from embeddings.json,
    question vectors from query-vectors.json. No model runs here."""
    cache = json.loads((ROOT / "ch05" / "embeddings.json").read_text(encoding="utf-8"))
    queries = json.loads((ROOT / "ch05" / "query-vectors.json").read_text(encoding="utf-8"))
    chunks = {}
    for entry in cache["chunks"]:
        metadata = entry["metadata"]
        key = (f"{metadata['product']}/{metadata['version']}/{metadata['clause_id']}"
               if "clause_id" in metadata else f"doc:{metadata['doc_id']}")
        chunks[key] = entry["vector"]
    return {"model": cache["model"], "dimension": cache["dimension"], "chunks": chunks,
            "queries": {q["text"]: q["vector"] for q in queries["queries"]
                        if not q["name"].endswith("no_prefix")}}
# region: payload
def chunk_key(metadata: dict) -> str:
    """The unique key from chapter 2, or the document id."""
    if "clause_id" in metadata:
        return f"{metadata['product']}/{metadata['version']}/{metadata['clause_id']}"
    return f"doc:{metadata['doc_id']}"

def chunks_with_payload(corpus: dict) -> list[dict]:
    """One chunk per clause, one per supporting document. The payload is
    chapter 2's metadata, copied from the corpus, never typed twice."""
    chunks = [{"text": f"Clause {c['clause_id']} {c['heading']}\n{c['text']}",
               "metadata": {field: c[field] for field in CLAUSE_FIELDS}}
              for c in corpus["clauses"]]
    for document in corpus["supporting_documents"]:
        metadata = {field: document[field] for field in
                    ("doc_id", "product", "doc_type", "authority", "status",
                     "applies_to_versions", "requires_purchase", "source_file")}
        # Dates as YYYYMMDD integers, so a range test is a number test.
        metadata["effective_from_int"] = int(document["effective_from"].replace("-", ""))
        metadata["effective_to_int"] = int(document["effective_to"].replace("-", ""))
        chunks.append({"text": document["text"], "metadata": metadata})
    return chunks
# endregion
# region: build
def build_store(chunks: list[dict], vectors: dict):
    """Store text, vector and payload together, in local mode: files on
    disk under workspace/, no server. CachedEmbeddings hands Qdrant the
    chapter 5 vector matched to each chunk text; it never sees the model."""
    from langchain_core.documents import Document
    from langchain_core.embeddings import Embeddings
    from langchain_qdrant import QdrantVectorStore

    by_text: dict[str, list[list[float]]] = {}
    for chunk in chunks:
        by_text.setdefault(chunk["text"], []).append(vectors["chunks"][chunk_key(chunk["metadata"])])

    class CachedEmbeddings(Embeddings):
        def embed_documents(self, texts: list[str]) -> list[list[float]]:
            # Qdrant asks in batches; answer for the texts asked about.
            # Identical clause texts in two versions share a queue.
            return [by_text[text].pop(0) if text in by_text
                    else [0.0] * vectors["dimension"] for text in texts]

        def embed_query(self, text: str) -> list[float]:
            return vectors["queries"][text]

    documents = [Document(page_content=chunk["text"], metadata=chunk["metadata"])
                 for chunk in chunks]
    STORE_PATH.parent.mkdir(parents=True, exist_ok=True)
    # Measured on langchain-qdrant 1.2.0: local mode takes path= here.
    # Passing a ready-made client= to from_documents is rejected.
    return QdrantVectorStore.from_documents(
        documents, embedding=CachedEmbeddings(), path=str(STORE_PATH),
        collection_name=COLLECTION, force_recreate=True)
# endregion
def demo() -> str:
    corpus, vectors = load_corpus(), load_vectors()
    chunks = chunks_with_payload(corpus)
    store = build_store(chunks, vectors)
    count = store.client.count(COLLECTION).count
    store.client.close()
    by_product = Counter(chunk["metadata"]["product"] for chunk in chunks)
    example = next(c["metadata"] for c in chunks if chunk_key(c["metadata"]) == "family-health/2024/3.2")
    lines = [f"Vectors: {vectors['model']}, {vectors['dimension']} numbers each, cached from chapter 5",
             f"Collection '{COLLECTION}' built in local mode at workspace/qdrant-clauses",
             f"Points stored: {count} (128 clauses + 4 supporting documents)",
             "Points by product: " + ", ".join(f"{p} {by_product[p]}" for p in sorted(by_product)),
             "", "One point's payload, Family Health 2024 Clause 3.2:"]
    for field in CLAUSE_FIELDS:
        lines.append(f"  {field}: {example[field]}")
    lines += ["", "The vector finds neighbours. The payload says which",
              "product and version a neighbour is allowed to be."]
    return "\n".join(lines) + "\n"

if __name__ == "__main__":
    if os.environ.get("OFFLINE") == "1":
        print(RECORDING.read_text(encoding="utf-8"), end="")
    else:
        output = demo(); print(output, end="")
        if "--record" in sys.argv:
            RECORDING.parent.mkdir(parents=True, exist_ok=True)
            RECORDING.write_text(output, encoding="utf-8")
            print(f"[recorded to {RECORDING.name}]")
