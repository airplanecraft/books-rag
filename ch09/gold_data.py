"""Load the frozen gold set and rank chunks against its questions.
Book: Chapter 9, section 9.4
Run: python3 ch09/score_retrieval.py
"""
from __future__ import annotations
import json, math, os, urllib.error, urllib.request
from pathlib import Path
import yaml
ROOT = Path(__file__).parent.parent
CACHE = Path(__file__).parent / "query-vectors.json"
MODEL, HOST = "qwen3-embedding:0.6b", os.environ.get(
    "OLLAMA_HOST", "http://127.0.0.1:11434")
INSTRUCTION = ("Instruct: Given a question about insurance policy terms, "
               "retrieve the clause that answers it\nQuery: ")
MAIN = ("single_version_fact", "numeric_date_exact", "exclusion",
        "multi_hop", "induced_wrong_version")

def embed_questions(questions: list[dict]) -> dict:
    """Embed every question once and cache it. Scoring needs no model
    after this; the cache in the repository already holds all 72."""
    vectors = {}
    for start in range(0, len(questions), 8):
        batch = questions[start:start + 8]
        body = json.dumps({"model": MODEL, "input": [
            INSTRUCTION + q["question_en"] for q in batch]}).encode()
        request = urllib.request.Request(
            HOST + "/api/embed", data=body,
            headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(request, timeout=600) as reply:
                embedded = json.load(reply)["embeddings"]
        except urllib.error.URLError as error:
            raise SystemExit(f"Cannot reach Ollama at {HOST} ({error}). "
                             f"Start Ollama, then: ollama pull {MODEL}")
        for question, vector in zip(batch, embedded):
            vectors[question["id"]] = [round(v, 6) for v in vector]
    cache = {"model": MODEL, "dimension": len(next(iter(vectors.values()))),
             "instruction": INSTRUCTION,
             "source": "eval/gold-questions.yaml question_en, all 72",
             "questions": [{"id": q["id"], "category": q["category"],
                            "question": q["question_en"],
                            "vector": vectors[q["id"]]} for q in questions]}
    CACHE.write_text(json.dumps(cache, ensure_ascii=False,
                                separators=(",", ":")), encoding="utf-8")
    return vectors

def load() -> tuple[list[dict], list[dict], dict]:
    gold = yaml.safe_load((ROOT / "eval" / "gold-questions.yaml")
                          .read_text(encoding="utf-8"))
    questions = gold["questions"]
    chunks = json.loads((ROOT / "ch05" / "embeddings.json")
                        .read_text(encoding="utf-8"))["chunks"]
    if CACHE.exists():
        cached = json.loads(CACHE.read_text(encoding="utf-8"))
        vectors = {q["id"]: q["vector"] for q in cached["questions"]}
    else:
        vectors = {}
    if any(q["id"] not in vectors for q in questions):
        vectors = embed_questions(questions)
    return questions, chunks, vectors

# region: rank
def in_pool(metadata: dict, product: str, version: str) -> bool:
    """Chapter 6's filter as a pool test: right product, and either
    the clause version matches or a supporting document lists the
    version in applies_to_versions."""
    if metadata["product"] != product:
        return False
    return (metadata.get("version") == version
            or version in metadata.get("applies_to_versions", []))

def rank(vector: list[float], chunks: list[dict],
         product: str | None = None, version: str | None = None,
         k: int = 10) -> list[tuple[float, dict]]:
    """Cosine ranking inside the pool. No product and version means
    no filter: all 132 chunks compete, the chapter 1 failure."""
    length = math.sqrt(sum(v * v for v in vector))
    scored = []
    for chunk in chunks:
        metadata = chunk["metadata"]
        if product and not in_pool(metadata, product, version):
            continue
        other = chunk["vector"]
        score = (sum(a * b for a, b in zip(vector, other)) / length
                 / math.sqrt(sum(b * b for b in other)))
        name = metadata.get("clause_id") or metadata["doc_id"]
        scored.append((-score, metadata["product"],
                       metadata.get("version", ""), name, metadata))
    scored.sort(key=lambda item: item[:4])
    return [(-item[0], item[4]) for item in scored[:k]]

def triple(metadata: dict) -> tuple | None:
    if "clause_id" not in metadata: return None
    return (metadata["product"], metadata["version"], metadata["clause_id"])

def expected(question: dict) -> set[tuple]:
    version = question["expected_versions"][0]
    return {(question["product"], version, clause)
            for clause in question["expected_clause_ids"]}
# endregion

