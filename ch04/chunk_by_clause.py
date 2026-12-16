"""Cut the corpus into one chunk per clause, labels attached.
Book: Chapter 4, section 4.2
Run: python3 ch04/chunk_by_clause.py
"""
from __future__ import annotations
import os, sys, textwrap
from pathlib import Path
import yaml

ROOT = Path(__file__).parent.parent
RECORDING = ROOT / "recordings" / "ch04-clause-chunks.txt"
METADATA_FIELDS = ("product", "version", "clause_id", "section", "heading",
                   "doc_type", "authority", "status", "page_start", "page_end", "source_file")

def load_corpus() -> dict:
    path = ROOT / "corpus" / "clauses.yaml"
    return yaml.safe_load(path.read_text(encoding="utf-8"))

# region: clause-chunks
def clause_block(clause: dict) -> str:
    """The chunk text: heading line first, then the clause itself."""
    return f"Clause {clause['clause_id']} {clause['heading']}\n{clause['text']}"

def clause_chunks(corpus: dict) -> list[dict]:
    """One chunk per clause. The text is the clause; the labels travel."""
    return [{"text": clause_block(clause),
             "metadata": {f: clause[f] for f in METADATA_FIELDS}} for clause in corpus["clauses"]]

def supporting_chunks(corpus: dict) -> list[dict]:
    """Endorsements, brochure and FAQ have no clause number: one chunk
    per document, keyed by the document, scope fields attached."""
    fields = ("doc_id", "doc_type", "product", "authority", "status",
              "applies_to_versions", "requires_purchase", "source_file")
    return [{"text": document["text"], "metadata": {f: document[f] for f in fields}}
            for document in corpus["supporting_documents"]]
# endregion


# region: parent-split
def split_long_clause(chunk: dict, max_characters: int) -> list[dict]:
    """Split one clause chunk at sentence ends. Every child keeps the
    full metadata and names its parent clause, so the whole clause can
    be fetched back when a child is retrieved."""
    if len(chunk["text"]) <= max_characters:
        return [chunk]
    heading, body = chunk["text"].split("\n", 1)
    sentences = [part.removesuffix(".") + "." for part in body.split(". ") if part]
    metadata = chunk["metadata"]
    parent = f"{metadata['product']}/{metadata['version']}/{metadata['clause_id']}"
    children, current = [], heading
    for sentence in sentences:
        if len(current) + 1 + len(sentence) > max_characters and current != heading:
            children.append(current)
            current = heading
        joiner = "\n" if current == heading else " "
        current = current + joiner + sentence
    children.append(current)
    return [{"text": text, "metadata": {**metadata, "parent_clause": parent,
             "part": number, "parts": len(children)}}
            for number, text in enumerate(children, start=1)]
# endregion

def document_text(clauses: list[dict]) -> tuple[str, list]:
    """One wording as one text, with the span each clause occupies."""
    text, spans = "", []
    for clause in clauses:
        block = clause_block(clause)
        spans.append((len(text), len(text) + len(block), clause))
        text += block + "\n\n"
    return text.rstrip(), spans

def documents(corpus: dict) -> list[tuple[str, list]]:
    grouped: dict[tuple[str, str], list[dict]] = {}
    for clause in corpus["clauses"]:
        grouped.setdefault((clause["product"], clause["version"]), []).append(clause)
    return [document_text(clauses) for clauses in grouped.values()]

def demo() -> str:
    corpus = load_corpus()
    chunks, supporting = clause_chunks(corpus), supporting_chunks(corpus)
    lengths = [len(chunk["text"]) for chunk in chunks]
    example = next(c for c in chunks if (c["metadata"]["product"],
                   c["metadata"]["version"], c["metadata"]["clause_id"])
                   == ("family-health", "2024", "5.4"))
    meta = example["metadata"]
    lines = [f"Clause chunks: {len(chunks)} (one per clause, heading included)",
             f"Supporting-document chunks: {len(supporting)} (endorsements, brochure, FAQ)",
             f"Clause chunk length: {min(lengths)} to {max(lengths)} characters, "
             f"mean {round(sum(lengths) / len(lengths))}",
             "", "One chunk, whole, with its labels:"]
    for line in example["text"].split("\n"):
        lines += textwrap.wrap(line, 88, initial_indent="  ", subsequent_indent="  ")
    lines += [f"  metadata: product={meta['product']} version={meta['version']} clause_id={meta['clause_id']}",
              f"            section={meta['section']} heading={meta['heading']!r} doc_type={meta['doc_type']}",
              f"            authority={meta['authority']} status={meta['status']} "
              f"pages={meta['page_start']}-{meta['page_end']} source={meta['source_file']}",
              "", "The same clause with the size cap lowered to 240 characters:"]
    for child in split_long_clause(example, max_characters=240):
        child_meta = child["metadata"]
        lines.append(f"  part {child_meta['part']} of {child_meta['parts']}: "
                     f"{len(child['text'])} characters, parent_clause={child_meta['parent_clause']}")
        for line in child["text"].split("\n"):
            lines += textwrap.wrap(line, 88, initial_indent="    ", subsequent_indent="    ")
    lines += ["A child can be retrieved on its own words. The parent",
              "link fetches the whole clause before anyone answers."]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    if os.environ.get("OFFLINE") == "1":
        print(RECORDING.read_text(encoding="utf-8"), end="")
    else:
        output = demo(); print(output, end="")
        if "--record" in sys.argv:
            RECORDING.write_text(output, encoding="utf-8"); print(f"[recorded to {RECORDING.name}]")
