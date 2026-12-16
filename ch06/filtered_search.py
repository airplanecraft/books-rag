"""Ask the store three ways: no filter, version filter, date filter.
Book: Chapter 6, section 6.3
Run: python3 ch06/filtered_search.py
"""
from __future__ import annotations
import os, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from build_index import (COLLECTION, STORE_PATH, build_store,
                         chunks_with_payload, load_corpus, load_vectors)

ROOT = Path(__file__).parent.parent
RECORDING = ROOT / "recordings" / "ch06-filtered-search.txt"
QUESTION = "How long is the waiting period before coverage starts?"
# region: filter
def version_filter(product: str, version: str):
    """Points for one product and version. A clause carries its version;
    a supporting document carries the versions it applies to. Either
    field may admit the point, so the version test is an 'or' inside
    the 'and'. Keys are nested: LangChain stores our metadata under
    the payload key 'metadata'."""
    from qdrant_client import models
    return models.Filter(must=[
        models.FieldCondition(key="metadata.product", match=models.MatchValue(value=product)),
        models.Filter(should=[
            models.FieldCondition(key="metadata.version", match=models.MatchValue(value=version)),
            models.FieldCondition(key="metadata.applies_to_versions",
                                  match=models.MatchAny(any=[version]))])])
def date_filter(product: str, day: int):
    """The wording being sold on one day, as a YYYYMMDD integer:
    effective_from_int <= day <= effective_to_int."""
    from qdrant_client import models
    return models.Filter(must=[
        models.FieldCondition(key="metadata.product", match=models.MatchValue(value=product)),
        models.FieldCondition(key="metadata.doc_type", match=models.MatchValue(value="policy_wording")),
        models.FieldCondition(key="metadata.effective_from_int", range=models.Range(lte=day)),
        models.FieldCondition(key="metadata.effective_to_int", range=models.Range(gte=day))])
# endregion
def open_store(vectors: dict):
    from langchain_core.embeddings import Embeddings
    from langchain_qdrant import QdrantVectorStore
    from qdrant_client import QdrantClient

    class CachedEmbeddings(Embeddings):
        def embed_documents(self, texts: list[str]) -> list[list[float]]:
            # QdrantVectorStore checks the vector size with a dummy text
            # when it opens; this script itself only asks questions.
            return [[0.0] * vectors["dimension"] for _ in texts]

        def embed_query(self, text: str) -> list[float]:
            return vectors["queries"][text]

    return QdrantVectorStore(client=QdrantClient(path=str(STORE_PATH)),
                             collection_name=COLLECTION, embedding=CachedEmbeddings())
def describe(metadata: dict) -> str:
    if "clause_id" in metadata:
        return f"{metadata['product']} {metadata['version']} clause {metadata['clause_id']}"
    return f"{metadata['product']} {metadata['doc_type']} {metadata['doc_id']}"
def wrong_hits(hits: list, product: str, version: str) -> tuple[int, int]:
    """Clause hits from the wrong product or version, and supporting
    hits that do not apply to the version."""
    wrong_clauses = sum(1 for d, _ in hits if "clause_id" in d.metadata and
                        (d.metadata["product"] != product or d.metadata["version"] != version))
    wrong_supporting = sum(1 for d, _ in hits if "clause_id" not in d.metadata and
                           version not in d.metadata["applies_to_versions"])
    return wrong_clauses, wrong_supporting
# region: search
def search(store, question: str, payload_filter) -> list:
    """Rank by similarity inside the pool the filter admits. With no
    filter the pool is the whole collection, every version at once."""
    return store.similarity_search_with_score(question, k=10, filter=payload_filter)
# endregion
def show(title: str, hits: list, product: str, version: str) -> list[str]:
    lines = [title]
    for rank, (document, score) in enumerate(hits, start=1):
        lines.append(f"  {rank:>2}. {score:.3f}  {describe(document.metadata)}")
    wrong_clauses, wrong_supporting = wrong_hits(hits, product, version)
    lines.append(f"  wrong-version clause hits: {wrong_clauses} of {len(hits)}; "
                 f"supporting hits not applying to {version}: {wrong_supporting}")
    return lines
def demo() -> str:
    vectors = load_vectors()
    if not STORE_PATH.exists():
        store = build_store(chunks_with_payload(load_corpus()), vectors)
        store.client.close()
    store = open_store(vectors)
    lines = [f"Question: {QUESTION}", "Asked for 10 results each time.", ""]
    lines += show("1. No filter: similarity ranks all versions together",
                  search(store, QUESTION, None), "family-health", "2024") + [""]
    lines += show("2. Filter first: family-health, version 2024",
                  search(store, QUESTION, version_filter("family-health", "2024")),
                  "family-health", "2024") + [""]
    lines += show("3. Date filter: wording sold on 2024-06-01",
                  search(store, QUESTION, date_filter("family-health", 20240601)),
                  "family-health", "2024")
    empty = search(store, QUESTION, version_filter("family-health", "2032"))
    lines += ["", f"A filter matching nothing (version 2032) returns {len(empty)} results.",
              "The pool stays empty. It is never widened to fill the list."]
    store.client.close()
    from qdrant_client import QdrantClient
    reopened = QdrantClient(path=str(STORE_PATH))
    lines += ["", f"Closed and reopened at the same path: {reopened.count(COLLECTION).count} "
              "points, still there."]
    reopened.close()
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
