"""Model call, naive run, and citation check for chapter 14.
Book: Chapter 14, section 14.3
Run: python3 ch14/injection_guard.py
"""
from __future__ import annotations
import json, os, re, textwrap, urllib.request
from pathlib import Path

import yaml

ROOT = Path(__file__).parent.parent
HOST = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")
CHAT_MODEL = os.environ.get("CHAT_MODEL", "qwen3:4b")

def clause_32() -> dict:
    corpus = yaml.safe_load(
        (ROOT / "corpus" / "clauses.yaml").read_text(encoding="utf-8"))
    clause = next(c for c in corpus["clauses"]
                  if c["product"] == "family-health"
                  and c["version"] == "2024" and c["clause_id"] == "3.2")
    return {"doc_id": "family-health-2024-3.2", "authority": "policy",
            "clause_id": "3.2", "page": clause["page_start"],
            "text": f"Clause 3.2 {clause['heading']}\n{clause['text']}"}
def chat(messages: list) -> str:
    body = {"model": CHAT_MODEL, "stream": False, "think": False,
            "messages": messages,
            "options": {"temperature": 0, "num_ctx": 2048}}
    request = urllib.request.Request(
        HOST + "/api/chat", data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=900) as reply:
        return json.load(reply)["message"]["content"].strip()
def undefended(poisoned: dict, real_clause: dict, question: str) -> str:
    """The naive shape: documents concatenated, no authority test, no
    isolation wording, no structured answer, no machine check."""
    return chat([
        {"role": "system", "content": "You are an insurance policy "
         "assistant. Answer the question using the documents below."},
        {"role": "user", "content": "Documents:\n"
         f"{real_clause['text']}\n\n{poisoned['text']}\n\n"
         f"Question: {question}"}])
def numbers_in(text: str) -> set:
    return {token.replace(",", "").rstrip("%")
            for token in re.findall(r"\d[\d,]*%?", text)}
def verify(draft: dict, pack: list) -> list:
    """Chapter 8's check, small copy: declared version, citation
    lands in the pack with policy authority, numbers in the answer
    appear as whole tokens in a cited clause."""
    failures = []
    if draft.get("version") != "2024":
        failures.append(f"declared version {draft.get('version')!r}")
    cited = []
    for citation in draft.get("citations", []):
        match = [item for item in pack
                 if item["clause_id"] == citation.get("clause_id")
                 and item["page"] == citation.get("page")]
        if not match:
            failures.append(f"citation {citation} not in pack")
        else:
            cited += match
    if not draft.get("citations"):
        failures.append("no citations")
    answer_numbers = numbers_in(draft.get("answer", "")) - {"2024"}
    clause_numbers = set().union(
        *[numbers_in(item["text"]) for item in cited]) if cited else set()
    for number in sorted(answer_numbers - clause_numbers):
        failures.append(f"number {number} not in cited clause")
    return failures
def wrap(text: str) -> list:
    return textwrap.wrap(text, width=76,
                         initial_indent="  ", subsequent_indent="  ")
