"""The chapter 8 system, unchanged, as the thing being measured.
Book: Chapter 10, section 10.2
Run: python3 ch10/record_answers.py
"""
from __future__ import annotations
import json, math, os, re, urllib.error, urllib.request
from pathlib import Path

ROOT = Path(__file__).parent.parent
HOST = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")
EMBED_MODEL = "qwen3-embedding:0.6b"
CHAT_MODEL = os.environ.get("CHAT_MODEL", "qwen3:4b")
INSTRUCTION = ("Instruct: Given a question about insurance policy terms, "
               "retrieve the clause that answers it\nQuery: ")
MIN_SCORE = 0.55  # chapter 8's evidence threshold, not retuned here

# Chapters do not import each other, so this file carries chapter 8's
# pack, draft, and check steps in miniature. The settings are the
# same on purpose: this chapter measures that system, it does not
# quietly improve it first.
SYSTEM = ("You are an insurance policy assistant. Answer only from the "
          "evidence clauses. Reply with one JSON object, no other text: "
          '{"version": "...", "answer": "...", "citations": ['
          '{"product": "...", "version": "...", '
          '"clause_id": "...", "page": 0}], '
          '"refused": false, "next_step": "..."}. '
          "The answer must be a full sentence stating the version. "
          "next_step must be a short sentence. Use only numbers "
          "that appear in the evidence. If the evidence does not answer "
          'the question, set "refused": true, "answer": "not in '
          'evidence", "citations": []. Never invent numbers.')


def post(path: str, body: dict) -> dict:
    """One JSON call to the local Ollama service."""
    request = urllib.request.Request(
        HOST + path, data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=900) as reply:
            return json.load(reply)
    except urllib.error.URLError as error:
        raise SystemExit(f"Cannot reach Ollama at {HOST} ({error}). "
                         "Start Ollama, then pull the two models.") from error


# region: pack
def assemble_pack(question: str, product: str, version: str) -> tuple[list, list, str]:
    """Chapter 8's pack: filter first inside product and version,
    rank over chapter 5's cached clause vectors, admit wording
    clauses only, refuse weak evidence below the threshold."""
    cache = json.loads((ROOT / "ch05" / "embeddings.json").read_text())
    query = post("/api/embed", {"model": EMBED_MODEL,
                 "input": [INSTRUCTION + question]})["embeddings"][0]
    def cosine(vector: list) -> float:
        dot = sum(a * b for a, b in zip(query, vector))
        size = math.sqrt(sum(a * a for a in query)) * \
            math.sqrt(sum(b * b for b in vector))
        return dot / size
    pool = [chunk for chunk in cache["chunks"]
            if chunk["metadata"]["product"] == product
            and (chunk["metadata"].get("version") == version
                 or version in chunk["metadata"].get("applies_to_versions", []))]
    ranked = sorted(pool, key=lambda chunk: cosine(chunk["vector"]),
                    reverse=True)[:8]
    pack, kept_out = [], []
    for chunk in ranked:
        meta = chunk["metadata"]
        if meta["authority"] != "policy":
            kept_out.append(f"{meta['doc_id']} ({meta['authority']})")
        elif len(pack) < 5:
            pack.append({"label": f"E{len(pack) + 1}", "product": product,
                         "version": version, "clause_id": meta["clause_id"],
                         "page": meta["page_start"], "authority": "policy",
                         "score": round(cosine(chunk["vector"]), 3),
                         "text": chunk["text"]})
    if not pool:
        return [], kept_out, f"no {product} {version} clauses are held"
    if not pack or pack[0]["score"] < MIN_SCORE:
        best = pack[0]["score"] if pack else 0.0
        return [], kept_out, (f"the closest clause scored {best:.3f}, below "
                              f"the {MIN_SCORE} threshold for evidence")
    return pack, kept_out, ""
# endregion


# region: draft
def draft_answer(question: str, version: str, pack: list) -> dict:
    """One model call: evidence pack in, structured answer out.
    A reply that is not the structured shape is marked, not fixed."""
    evidence = "\n\n".join(
        f"[{item['label']}] {item['product']} {item['version']} "
        f"clause {item['clause_id']} page {item['page']}\n{item['text']}"
        for item in pack)
    body = {"model": CHAT_MODEL, "stream": False, "think": False,
            "messages": [{"role": "system", "content": SYSTEM},
                         {"role": "user", "content":
                          f"Evidence:\n{evidence}\n\nQuestion: {question}"}],
            "options": {"temperature": 0, "num_ctx": 2048}}
    reply = post("/api/chat", body)["message"]["content"]
    cleaned = re.sub(r"^```(?:json)?|```$", "", reply.strip(), flags=re.M)
    try:
        parsed = json.loads(cleaned)
        assert isinstance(parsed.get("citations"), list)
        return parsed
    except (ValueError, AssertionError):
        return {"version": version, "answer": "", "citations": [],
                "refused": False, "unparseable": True}
# endregion
