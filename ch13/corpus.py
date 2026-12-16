"""The corpus split into before and new, with deterministic ids.
Book: Chapter 13, section 13.2
Run: python3 ch13/update_index.py
"""
from __future__ import annotations
import json, uuid
from pathlib import Path
import yaml

ROOT = Path(__file__).parent.parent
COLLECTION = "clauses"
CLAUSE_FIELDS = ("product", "version", "clause_id", "section", "heading",
                 "doc_type", "authority", "status", "effective_from_int",
                 "effective_to_int", "page_start", "source_file")
NEW_DOCS = ("endorsement-2026-direct-billing", "brochure-family-health-2026")

def load_corpus() -> dict:
    return yaml.safe_load((ROOT / "corpus" / "clauses.yaml")
                          .read_text(encoding="utf-8"))

def load_vectors() -> dict:
    """Chapter 5's cached chunk vectors, keyed by the unique key.
    Updating an index embeds only new text; here even the new
    wording's vectors are already cached, so no model runs."""
    cache = json.loads((ROOT / "ch05" / "embeddings.json")
                       .read_text(encoding="utf-8"))
    vectors = {}
    for entry in cache["chunks"]:
        metadata = entry["metadata"]
        vectors[chunk_key(metadata)] = entry["vector"]
    return {"model": cache["model"], "dimension": cache["dimension"],
            "chunks": vectors}

# region: keys
def chunk_key(metadata: dict) -> str:
    """Chapter 2's unique key, or the document id."""
    if "clause_id" in metadata:
        return (f"{metadata['product']}/{metadata['version']}"
                f"/{metadata['clause_id']}")
    return f"doc:{metadata['doc_id']}"

def point_id(metadata: dict) -> str:
    """A deterministic id from the key. The same clause always gets
    the same id, so an upsert corrects its point in place instead
    of adding a second copy beside it."""
    return str(uuid.uuid5(uuid.NAMESPACE_URL, chunk_key(metadata)))
# endregion

def all_chunks(corpus: dict) -> list[dict]:
    """One chunk per clause and per supporting document, payload
    copied from the corpus (chapter 6's discipline, repeated here
    because chapters do not import each other)."""
    chunks = [{"text": f"Clause {c['clause_id']} {c['heading']}\n{c['text']}",
               "metadata": {field: c[field] for field in CLAUSE_FIELDS}}
              for c in corpus["clauses"]]
    for document in corpus["supporting_documents"]:
        metadata = {field: document[field] for field in
                    ("doc_id", "product", "doc_type", "authority", "status",
                     "applies_to_versions", "requires_purchase",
                     "source_file")}
        metadata["effective_from_int"] = int(
            document["effective_from"].replace("-", ""))
        metadata["effective_to_int"] = int(
            document["effective_to"].replace("-", ""))
        chunks.append({"text": document["text"], "metadata": metadata})
    return chunks

def is_new(metadata: dict) -> bool:
    """What lands with the 2026 wording: its 22 clauses, the
    direct-billing endorsement, and the brochure."""
    if "clause_id" in metadata:
        return (metadata["product"] == "family-health"
                and metadata["version"] == "2026")
    return metadata["doc_id"] in NEW_DOCS

def before_chunks(corpus: dict) -> list[dict]:
    """The index as it stood while 2025 was sold: everything except
    the 2026 arrivals, with 2025-era status set back to current.
    The corpus file stores end-state status, so the drill restores
    the two values the update will flip."""
    chunks = []
    for chunk in all_chunks(corpus):
        metadata = dict(chunk["metadata"])
        if is_new(metadata):
            continue
        if (metadata.get("version") == "2025"
                and metadata["product"] == "family-health"):
            metadata["status"] = "current"
        if metadata.get("doc_id") == "endorsement-2024-dental-rider":
            metadata["status"] = "current"
        chunks.append({"text": chunk["text"], "metadata": metadata})
    return chunks

def new_chunks(corpus: dict) -> list[dict]:
    return [chunk for chunk in all_chunks(corpus)
            if is_new(chunk["metadata"])]

def flip_keys(corpus: dict) -> list[dict]:
    """Metadata of the points whose status flips to superseded:
    the 2025 wording and the dental rider. Nothing is deleted;
    their policies and rider holders still claim under them."""
    keys = []
    for chunk in before_chunks(corpus):
        metadata = chunk["metadata"]
        if metadata["status"] == "current" and (
                metadata.get("version") == "2025"
                and metadata["product"] == "family-health"
                or metadata.get("doc_id")
                == "endorsement-2024-dental-rider"):
            keys.append(metadata)
    return keys

