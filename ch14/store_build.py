"""Store build for chapter 14: chapter 6 chunks, permission payload.
Book: Chapter 14, section 14.2
Run: python3 ch14/permission_filter.py
"""
from __future__ import annotations
import json
from pathlib import Path

import yaml

ROOT = Path(__file__).parent.parent
STORE_PATH = ROOT / "workspace" / "qdrant-ch14"

def chunks_with_payload(drill_documents: list, allowed_roles) -> list:
    corpus = yaml.safe_load(
        (ROOT / "corpus" / "clauses.yaml").read_text(encoding="utf-8"))
    fields = ("product", "version", "clause_id", "doc_type",
              "authority", "page_start", "source_file")
    chunks = [{"text": f"Clause {c['clause_id']} {c['heading']}\n{c['text']}",
               "metadata": {**{f: c[f] for f in fields},
                            "requires_purchase": False}}
              for c in corpus["clauses"]]
    for document in corpus["supporting_documents"]:
        metadata = {f: document[f] for f in
                    ("doc_id", "product", "doc_type", "authority",
                     "applies_to_versions", "requires_purchase")}
        chunks.append({"text": document["text"], "metadata": metadata})
    for document in drill_documents:
        chunks.append({"text": document["text"],
                       "metadata": {k: v for k, v in document.items()
                                    if k != "text"}})
    for chunk in chunks:
        chunk["metadata"]["allowed_roles"] = allowed_roles(chunk["metadata"])
    return chunks
def build_store(chunks: list, drill_documents: list):
    """Chapter 6's local store, rebuilt with the permission payload.
    Vectors are chapter 5's cache plus the drill vectors embedded
    once with qwen3-embedding:0.6b and cached beside this file."""
    from langchain_core.documents import Document
    from langchain_core.embeddings import Embeddings
    from langchain_qdrant import QdrantVectorStore
    cache = json.loads((ROOT / "ch05" / "embeddings.json").read_text())
    drill_file = json.loads(
        (Path(__file__).parent / "drill-vectors.json").read_text())
    drill = drill_file["vectors"]
    queries = json.loads((ROOT / "ch05" / "query-vectors.json").read_text())
    by_text = {}
    for entry in cache["chunks"]:
        by_text.setdefault(entry["text"], []).append(entry["vector"])
    for document in drill_documents:
        by_text[document["text"]] = [drill[document["doc_id"]]]
    question_vectors = {
        "How long is the waiting period before coverage starts?":
            next(q["vector"] for q in queries["queries"]
                 if q["name"] == "en_waiting"),
        **drill_file["queries"]}
    class CachedEmbeddings(Embeddings):
        def embed_documents(self, texts: list) -> list:
            return [by_text[text].pop(0) if text in by_text
                    else [0.0] * 1024 for text in texts]
        def embed_query(self, text: str) -> list:
            return question_vectors[text]
    documents = [Document(page_content=c["text"], metadata=c["metadata"])
                 for c in chunks]
    STORE_PATH.parent.mkdir(parents=True, exist_ok=True)
    return QdrantVectorStore.from_documents(
        documents, embedding=CachedEmbeddings(), path=str(STORE_PATH),
        collection_name="clauses", force_recreate=True)
def version_only_filter(product: str, version: str):
    from qdrant_client import models
    return models.Filter(must=[
        models.FieldCondition(key="metadata.product",
                              match=models.MatchValue(value=product)),
        models.Filter(should=[
            models.FieldCondition(key="metadata.version",
                                  match=models.MatchValue(value=version)),
            models.FieldCondition(key="metadata.applies_to_versions",
                                  match=models.MatchAny(any=[version]))])])
def describe(metadata: dict) -> str:
    if "clause_id" in metadata:
        return (f"{metadata['product']} {metadata['version']} "
                f"clause {metadata['clause_id']}")
    return f"{metadata['product']} {metadata['doc_type']} {metadata['doc_id']}"
def forbidden(metadata: dict, role: str, product_line: str,
              rider: bool) -> bool:
    if role not in metadata["allowed_roles"]:
        return True
    if product_line and metadata["product"] != product_line:
        return True
    if metadata.get("requires_purchase") and not rider:
        return True
    version = metadata.get("version")
    return version != "2024" and "2024" not in metadata.get(
        "applies_to_versions", [])
def show(title: str, hits: list, role: str, product_line: str,
         rider: bool) -> list:
    lines = [title]
    for rank, (document, score) in enumerate(hits[:5], start=1):
        lines.append(f"  {rank}. {score:.3f}  {describe(document.metadata)}")
    bad = sum(1 for d, _ in hits
              if forbidden(d.metadata, role, product_line, rider))
    present = {name: any(d.metadata.get("doc_id") == doc_id
                          for d, _ in hits)
               for name, doc_id in
               (("dental rider", "endorsement-2024-dental-rider"),
                ("agent script", "agent-script-waiting-2024"),
                ("internal note", "internal-underwriting-note-2024"))}
    lines.append(f"  forbidden hits: {bad} of {len(hits)}")
    lines.append("  present: " + "; ".join(
        f"{name} {'yes' if seen else 'no'}"
        for name, seen in present.items()))
    return lines
