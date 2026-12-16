"""Retrieve only the right version, then measure top-k, threshold, MMR.
Book: Chapter 7, section 7.4
Run: python3 ch07/version_retriever.py
"""
from __future__ import annotations
import json, os, sys, yaml
from pathlib import Path
ROOT = Path(__file__).parent.parent; RECORDING = ROOT / "recordings" / "ch07-version-retriever.txt"
STORE_PATH = ROOT / "workspace" / "qdrant-ch07"; COLLECTION = "clauses"; CLAUSE_FIELDS = ("product", "version", "clause_id", "section", "heading", "doc_type", "authority", "status", "effective_from_int", "effective_to_int", "page_start", "source_file")
def load_data() -> tuple[list[dict], dict, list[dict]]:
    """Corpus chunks plus cached vectors. No model runs here."""
    corpus = yaml.safe_load((ROOT / "corpus" / "clauses.yaml").read_text("utf-8")); chunks = [{"text": f"Clause {c['clause_id']} {c['heading']}\n{c['text']}", "metadata": {f: c[f] for f in CLAUSE_FIELDS}} for c in corpus["clauses"]]
    for d in corpus["supporting_documents"]:
        metadata = {f: d[f] for f in ("doc_id", "product", "doc_type", "authority", "status", "applies_to_versions", "requires_purchase", "source_file")}
        metadata["effective_from_int"] = int(d["effective_from"].replace("-", "")); metadata["effective_to_int"] = int(d["effective_to"].replace("-", ""))
        chunks.append({"text": d["text"], "metadata": metadata})
    cache = json.loads((ROOT / "ch05" / "embeddings.json").read_text("utf-8")); subset = json.loads((Path(__file__).parent / "query-vectors.json").read_text("utf-8")); waiting = json.loads((ROOT / "ch05" / "query-vectors.json").read_text("utf-8"))
    vectors = {"dimension": cache["dimension"], "chunks": {}, "queries": {}}
    for entry in cache["chunks"]: vectors["chunks"][chunk_key(entry["metadata"])] = entry["vector"]
    vectors["queries"].update({q["question"]: q["vector"] for q in subset["questions"]})
    vectors["queries"].update({q["text"]: q["vector"] for q in waiting["queries"] if q["name"] == "en_waiting"})
    return chunks, vectors, subset["questions"]
def chunk_key(m: dict) -> str: return f"{m['product']}/{m['version']}/{m['clause_id']}" if "clause_id" in m else f"doc:{m['doc_id']}"
def build_store(chunks: list[dict], vectors: dict):
    """Chapter 6's store rebuilt here, so this folder stands alone."""
    from langchain_core.documents import Document; from langchain_core.embeddings import Embeddings; from langchain_qdrant import QdrantVectorStore
    by_text: dict[str, list[list[float]]] = {}
    for chunk in chunks: by_text.setdefault(chunk["text"], []).append(vectors["chunks"][chunk_key(chunk["metadata"])])
    class CachedEmbeddings(Embeddings):
        def embed_documents(self, texts: list[str]) -> list[list[float]]: return [by_text[t].pop(0) if t in by_text else [0.0] * vectors["dimension"] for t in texts]
        def embed_query(self, text: str) -> list[float]:
            if text not in vectors["queries"]: raise KeyError("no cached vector; embed with chapter 5's model first")
            return vectors["queries"][text]
    documents = [Document(page_content=c["text"], metadata=c["metadata"]) for c in chunks]; STORE_PATH.parent.mkdir(parents=True, exist_ok=True)
    return QdrantVectorStore.from_documents(documents, embedding=CachedEmbeddings(), path=str(STORE_PATH), collection_name=COLLECTION, force_recreate=True)
# region: retriever
def version_filter(product: str, version: str):
    """Chapter 6's payload filter: product must match, and either the
    clause version equals the asked version or a supporting document
    lists it in applies_to_versions. Keys nest under metadata."""
    from qdrant_client import models
    return models.Filter(must=[
        models.FieldCondition(key="metadata.product",
                              match=models.MatchValue(value=product)),
        models.Filter(should=[
            models.FieldCondition(key="metadata.version",
                                  match=models.MatchValue(value=version)),
            models.FieldCondition(key="metadata.applies_to_versions",
                                  match=models.MatchAny(any=[version]))])])
def make_retriever(store, product: str | None, version: str | None, k: int = 5,
                   search_type: str = "similarity"):
    """The version-aware retriever. The filter rides in search_kwargs,
    so the store shrinks the pool before ranking; k is how many ranked
    chunks come back. MMR adds fetch_k candidates and lambda_mult."""
    search_kwargs: dict = {"k": k}
    if product and version:
        search_kwargs["filter"] = version_filter(product, version)
    if search_type == "mmr": search_kwargs.update(fetch_k=20, lambda_mult=0.5)
    return store.as_retriever(search_type=search_type,
                              search_kwargs=search_kwargs)
# endregion
def describe(m: dict) -> str: return f"{m['product']} {m['version']} clause {m['clause_id']}" if "clause_id" in m else f"{m['product']} {m['doc_type']} {m['doc_id']}"
def count_hits(documents: list, question: dict) -> tuple[bool, int]:
    """Expected clause present? Wrong product-or-version clauses?"""
    found = any(d.metadata.get("clause_id") == question["clause_id"] and d.metadata.get("version") == question["version"] and d.metadata.get("product") == question["product"] for d in documents); wrong = sum(1 for d in documents if "clause_id" in d.metadata and (d.metadata["product"] != question["product"] or d.metadata["version"] != question["version"])); return found, wrong
# region: measure
SETTINGS = [  # label, search type, k, filtered, score threshold
    ("no filter, top-5", "similarity", 5, False, None),
    ("version filter, top-1", "similarity", 1, True, None),
    ("version filter, top-3", "similarity", 3, True, None),
    ("version filter, top-5", "similarity", 5, True, None),
    ("version filter, top-10", "similarity", 10, True, None),
    ("MMR, no filter, k=5", "mmr", 5, False, None),
    ("MMR, version filter, k=5", "mmr", 5, True, None),
    ("filter, keep score >= 0.50", "threshold", 10, True, 0.50),
    ("filter, keep score >= 0.60", "threshold", 10, True, 0.60),
    ("no filter, keep score >= 0.60", "threshold", 10, False, 0.60)]
def measure(store, questions: list[dict]) -> list[str]:
    """Same fixed questions, every setting, plain counts only."""
    lines = [f"{'setting':<32} {'expected found':>14} "
             f"{'wrong hits':>10} {'returned':>8} {'empty':>5}"]
    for label, search_type, k, filtered, threshold in SETTINGS:
        found = wrong = returned = empty = 0
        for question in questions:
            product, version = ((question["product"], question["version"])
                                if filtered else (None, None))
            if search_type == "threshold":
                hits = store.similarity_search_with_score(
                    question["question"], k=k,
                    filter=version_filter(product, version) if filtered else None)
                documents = [d for d, score in hits if score >= threshold]
            else:
                documents = make_retriever(store, product, version, k,
                                           search_type).invoke(question["question"])
            hit, bad = count_hits(documents, question)
            found += hit; wrong += bad; returned += len(documents); empty += not documents
        lines.append(f"{label:<32} {found:>9} of {len(questions):<3} "
                     f"{wrong:>10} {returned:>8} {empty:>5}")
    return lines
# endregion
def demo() -> str:
    chunks, vectors, questions = load_data(); store = build_store(chunks, vectors); first = questions[0]
    lines = [f"Store rebuilt: {store.client.count(COLLECTION).count} points.", f"Question {first['id']}: {first['question']}", f"Expected: {first['product']} {first['version']} clause {first['clause_id']}", ""]
    for title, payload_filter in (("Most similar first, no filter, top-5:", None), (f"Version filter first ({first['product']} {first['version']}), top-5:", version_filter(first["product"], first["version"]))):
        lines.append(title); hits = store.similarity_search_with_score(first["question"], k=5, filter=payload_filter)
        lines += [f"  {rank}. {score:.3f}  {describe(document.metadata)}" for rank, (document, score) in enumerate(hits, start=1)] + [""]
    lines += ["Twelve fixed questions (G001-G012), every setting:"] + measure(store, questions)
    waiting = "How long is the waiting period before coverage starts?"; relevance = store.similarity_search_with_relevance_scores(waiting, k=3)
    threshold = store.as_retriever(search_type="similarity_score_threshold", search_kwargs={"k": 5, "score_threshold": 0.5}).invoke(waiting)
    lines += ["", "LangChain relevance scores for the waiting question, top-3: " + ", ".join(f"{score:.3f}" for _, score in relevance),
              f"similarity_score_threshold at 0.5 returns {len(threshold)} documents.",
              "The raw cosine scores were near 0.69 in chapter 6. Check which",
              "score a threshold cuts before trusting the setting name."]
    store.client.close(); return "\n".join(lines) + "\n"
if __name__ == "__main__":
    if os.environ.get("OFFLINE") == "1": print(RECORDING.read_text(encoding="utf-8"), end="")
    else:
        output = demo(); print(output, end="")
        if "--record" in sys.argv:
            RECORDING.parent.mkdir(parents=True, exist_ok=True); RECORDING.write_text(output, encoding="utf-8"); print(f"[recorded to {RECORDING.name}]")
