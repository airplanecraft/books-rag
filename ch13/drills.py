"""Build the before index and the 2026 candidate, for both scripts.
Book: Chapter 13, section 13.2
Run: python3 ch13/update_index.py
"""
from __future__ import annotations
import shutil
from pathlib import Path
from audit import write_pointer
from corpus import before_chunks, flip_keys, new_chunks, point_id
from store import apply_update, build_index, copy_index, read_points

def build_pair(folder: Path, corpus: dict, vectors: dict) -> tuple:
    """Fresh drill state: idx-2025 live, idx-2026 candidate built
    from a copy. Returns both point lists, read back from disk."""
    if folder.exists():
        shutil.rmtree(folder)
    folder.mkdir(parents=True)
    build_index(folder / "idx-2025", before_chunks(corpus), vectors)
    write_pointer(folder, "idx-2025")
    copy_index(folder / "idx-2025", folder / "idx-2026")
    apply_update(folder / "idx-2026", new_chunks(corpus),
                 flip_keys(corpus), vectors)
    return (read_points(folder / "idx-2025"),
            read_points(folder / "idx-2026"))

def bad_candidate(folder: Path, corpus: dict, vectors: dict) -> list:
    """The labelled bad update: 2026 Clause 4.1 upserted under its
    own id, but with payload version mislabelled 2025, as if the
    loader took the version from the wrong folder."""
    copy_index(folder / "idx-2026", folder / "idx-2026-bad")
    bad = next(chunk for chunk in new_chunks(corpus)
               if chunk["metadata"].get("clause_id") == "4.1")
    bad_chunk = {"text": bad["text"],
                 "metadata": {**bad["metadata"], "version": "2025"}}
    apply_update(folder / "idx-2026-bad", [bad_chunk], [], vectors,
                 ids=[point_id(bad["metadata"])])
    return read_points(folder / "idx-2026-bad")
