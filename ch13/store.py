"""Index versions on disk: build, copy, update, read back, manifest.
Book: Chapter 13, section 13.2
Run: python3 ch13/update_index.py
"""
from __future__ import annotations
import shutil
from pathlib import Path
from corpus import chunk_key, point_id

COLLECTION = "clauses"

class CachedEmbeddings:
    """Hands Qdrant the cached vector matched to each chunk text
    (chapter 6). Built lazily: importing needs no Qdrant install."""
    def __new__(cls, chunks: list[dict], vectors: dict):
        from langchain_core.embeddings import Embeddings
        by_text: dict[str, list[list[float]]] = {}
        for chunk in chunks:
            by_text.setdefault(chunk["text"], []).append(
                vectors["chunks"][chunk_key(chunk["metadata"])])

        class Impl(Embeddings):
            def embed_documents(self, texts: list[str]) -> list[list[float]]:
                return [by_text[text].pop(0) if text in by_text
                        else [0.0] * vectors["dimension"]
                        for text in texts]
            def embed_query(self, text: str) -> list[float]:
                return [0.0] * vectors["dimension"]
        return Impl()

def build_index(path: Path, chunks: list[dict], vectors: dict) -> None:
    """Build one index version from scratch (the before state)."""
    from langchain_core.documents import Document
    from langchain_qdrant import QdrantVectorStore
    if path.exists():
        shutil.rmtree(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    documents = [Document(page_content=chunk["text"],
                          metadata=chunk["metadata"]) for chunk in chunks]
    store = QdrantVectorStore.from_documents(
        documents, embedding=CachedEmbeddings(chunks, vectors),
        path=str(path), collection_name=COLLECTION,
        ids=[point_id(chunk["metadata"]) for chunk in chunks],
        force_recreate=True)
    store.client.close()

def open_client(path: Path):
    from qdrant_client import QdrantClient
    return QdrantClient(path=str(path))

# region: update
def apply_update(path: Path, additions: list[dict], flips: list[dict],
                 vectors: dict, ids: list[str] | None = None) -> tuple:
    """Apply an update to a candidate copy: upsert the new points
    under their deterministic ids, flip status on the old points.
    The live index is never the one being written."""
    from langchain_core.documents import Document
    from langchain_qdrant import QdrantVectorStore
    client = open_client(path)
    store = QdrantVectorStore(
        client=client, collection_name=COLLECTION,
        embedding=CachedEmbeddings(additions, vectors))
    documents = [Document(page_content=chunk["text"],
                          metadata=chunk["metadata"])
                 for chunk in additions]
    store.add_documents(
        documents,
        ids=ids or [point_id(chunk["metadata"]) for chunk in additions])
    for metadata in flips:
        client.set_payload(COLLECTION, payload={"status": "superseded"},
                           points=[point_id(metadata)], key="metadata")
    client.close()
    return len(additions), len(flips)
# endregion

def delete_points(path: Path, metadatas: list[dict]) -> int:
    """Delete points by id. The caller records the reason."""
    from qdrant_client import models
    client = open_client(path)
    client.delete(COLLECTION, points_selector=models.PointIdsList(
        points=[point_id(metadata) for metadata in metadatas]))
    client.close()
    return len(metadatas)

def copy_index(source: Path, target: Path) -> None:
    """Copy a closed index version; the candidate is built from
    the copy, so a failed update leaves live files untouched."""
    if target.exists():
        shutil.rmtree(target)
    shutil.copytree(source, target)

def read_points(path: Path) -> list[dict]:
    """Every point with payload and vector, read back from the
    store. Scoring reads this, so it measures what the index holds."""
    client = open_client(path)
    points, offset = [], None
    while True:
        batch, offset = client.scroll(
            COLLECTION, limit=64, offset=offset,
            with_payload=True, with_vectors=True)
        for point in batch:
            points.append({"text": point.payload["page_content"],
                           "metadata": point.payload["metadata"],
                           "vector": point.vector})
        if offset is None:
            break
    client.close()
    return points
