"""Measure blind cutting against clause cutting on the real corpus.
Book: Chapter 4, section 4.3
Run: python3 ch04/compare_chunking.py
"""
from __future__ import annotations
import os, re, sys
from pathlib import Path; sys.path.insert(0, str(Path(__file__).parent))
from chunk_by_clause import clause_block, document_text, documents, load_corpus
RECORDING = Path(__file__).parent.parent / "recordings" / "ch04-compare.txt"
# region: fixed-length
def fixed_length(text: str, size: int, overlap: int) -> list[tuple[int, int]]:
    """Windows of `size` characters, stepping `size - overlap` each time.
    The cutter sees characters only. Clause boundaries mean nothing."""
    windows, start = [], 0
    while start < len(text):
        windows.append((start, min(len(text), start + size)))
        if start + size >= len(text): break
        start += size - overlap
    return windows
# endregion
# region: recursive
def recursive(text: str, size: int, overlap: int) -> list[tuple[int, int]]:
    """Cut at blank lines, then lines, then spaces; merge pieces up to
    `size`. Still blind to clauses: this chapter's small version."""
    pieces = [(0, len(text))]
    for separator in ("\n\n", "\n", " "):
        refined = []
        for start, end in pieces:
            if end - start <= size:
                refined.append((start, end)); continue
            position, index = start, text.find(separator, start, end)
            while index >= 0:
                refined.append((position, index + len(separator)))
                position = index + len(separator)
                index = text.find(separator, position, end)
            if position < end: refined.append((position, end))
        pieces = refined
    chunks, current = [], []
    for piece in pieces:
        if current and piece[1] - current[0][0] > size:
            chunks.append((current[0][0], current[-1][1])); keep, total = [], 0
            for old in reversed(current):  # overlap repeats trailing pieces
                if total + old[1] - old[0] > overlap: break
                keep.insert(0, old); total += old[1] - old[0]
            current = keep
            while current and piece[1] - current[0][0] > size: current.pop(0)
        current.append(piece)
    if current: chunks.append((current[0][0], current[-1][1]))
    return chunks
# endregion
# region: measure
def measure(docs: list, cut) -> dict:
    """Score one cutting rule against the clause spans it cannot see."""
    chunks = intact = mixed = split = number_sentences = characters = 0
    for text, spans in docs:
        windows = cut(text, spans); chunks += len(windows)
        characters += sum(end - start for start, end in windows)
        mixed += sum(1 for a, b in windows if sum(
            1 for s, e, _ in spans if s < b and a < e) >= 2)
        for start, end, clause in spans:
            intact += any(a <= start and end <= b for a, b in windows)
            body_at = start + len(clause_block(clause)) - len(clause["text"])
            for match in re.finditer(r"[^.]+\.", clause["text"]):
                if re.search(r"\d", match.group(0)):
                    number_sentences += 1
                    s, e = body_at + match.start(), body_at + match.end()
                    split += not any(a <= s and e <= b for a, b in windows)
    return {"chunks": chunks, "intact": intact, "mixed": mixed, "split": split,
            "number_sentences": number_sentences, "mean": round(characters / chunks),
            "characters": characters}
# endregion
def demo() -> str:
    corpus = load_corpus(); docs = documents(corpus); methods = [("clause chunks", lambda t, sp: [(s, e) for s, e, _ in sp]),
               ("fixed 500, overlap 0", lambda t, sp: fixed_length(t, 500, 0)),
               ("fixed 500, overlap 100", lambda t, sp: fixed_length(t, 500, 100)),
               ("recursive 500, overlap 50", lambda t, sp: recursive(t, 500, 50)),
               ("recursive 1000, overlap 100", lambda t, sp: recursive(t, 1000, 100))]
    rows, results = [], {}
    for name, cut in methods:
        row = results[name] = measure(docs, cut)
        rows.append(f"{name:<30} {row['chunks']:>6} {row['intact']:>4}/128 {row['mixed']:>6} {row['split']:>6} {row['mean']:>5}")
    family = [c for c in corpus["clauses"] if c["product"] == "family-health"]
    text, spans = document_text(family); windows = fixed_length(text, 500, 100)
    cross = sum(1 for a, b in windows if len(
        {c["version"] for s, e, c in spans if s < b and a < e}) >= 2)
    document_characters = sum(len(t) for t, _ in docs)
    duplicated = results["fixed 500, overlap 100"]["characters"]
    percent = round(100 * (duplicated - document_characters) / document_characters)
    wording = next(len(t) for t, sp in docs if (sp[0][2]["product"],
                   sp[0][2]["version"]) == ("family-health", "2024"))
    five = sum(len(t) for t, sp in docs if sp[0][2]["product"] == "family-health")
    mean = results["clause chunks"]["mean"]; total = results["clause chunks"]["number_sentences"]
    table = "\n".join(rows)
    return f"""Cutting 128 clauses in 8 wording documents, five ways:

{'method':<30} {'chunks':>6} {'intact':>7} {'mixed':>6} {'split':>6} {'mean':>5}
{table}

intact: clauses kept whole in one chunk. mixed: chunks holding
two or more clauses. split: number-bearing sentences (of {total})
that no single chunk contains whole. mean: characters per chunk.

One stream, five Family Health versions, fixed 500, overlap 100:
  {len(windows)} chunks, {cross} holding text from two versions.
  No single version label can describe those {cross} chunks.
Overlap cost per document: {duplicated:,} chunk characters for
  {document_characters:,} document characters ({percent} percent duplicated).

Character budget (characters, not model tokens):
  five clause chunks at the mean: {5 * mean:,} characters
  whole Family Health 2024 wording: {wording:,} characters
  all five Family Health versions: {five:,} characters
"""

if __name__ == "__main__":
    if os.environ.get("OFFLINE") == "1": print(RECORDING.read_text(encoding="utf-8"), end="")
    else:
        output = demo(); print(output, end="")
        if "--record" in sys.argv:
            RECORDING.write_text(output, encoding="utf-8"); print(f"[recorded to {RECORDING.name}]")
