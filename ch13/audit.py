"""The audit log, index manifests, and the live pointer.
Book: Chapter 13, section 13.5
Run: python3 ch13/update_index.py
"""
from __future__ import annotations
import hashlib, json, textwrap
from collections import Counter
from pathlib import Path
from corpus import chunk_key

def manifest(name: str, parent: str, points: list[dict],
             operations: str) -> dict:
    """Counts and a short content hash (keys, payloads, text)."""
    lines = sorted(
        chunk_key(p["metadata"]) + " " + json.dumps(
            p["metadata"], sort_keys=True) + " " + hashlib.sha256(
                p["text"].encode()).hexdigest()[:12] for p in points)
    digest = hashlib.sha256("\n".join(lines).encode()).hexdigest()[:12]
    versions = Counter(p["metadata"].get("version", "supporting")
                       for p in points)
    statuses = Counter(p["metadata"]["status"] for p in points)
    return {"name": name, "parent": parent, "points": len(points),
            "versions": dict(sorted(versions.items())),
            "statuses": dict(sorted(statuses.items())),
            "operations": operations, "hash": digest}

def write_pointer(folder: Path, name: str) -> None:
    (folder / "current.txt").write_text(name + "\n", encoding="utf-8")

def read_pointer(folder: Path) -> str:
    return (folder / "current.txt").read_text(encoding="utf-8").strip()

class AuditLog:
    """Append-only JSON lines. Sequence numbers stand in for clock
    timestamps so the recording reproduces byte for byte; a deployed
    log adds the timestamp and the actor to every entry."""
    def __init__(self, path: Path) -> None:
        self.path = path
        self.sequence = 0
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("", encoding="utf-8")

    def record(self, event: str, **fields: object) -> dict:
        self.sequence += 1
        entry = {"seq": self.sequence, "event": event, **fields}
        with self.path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, sort_keys=True) + "\n")
        return entry

    def entries(self) -> list[dict]:
        return [json.loads(line) for line in
                self.path.read_text(encoding="utf-8").splitlines()]

def format_entry(entry: dict) -> str:
    """One audit entry as a short line, for print. The JSON line on
    disk keeps every field; this is the human-readable excerpt."""
    parts = [f"seq {entry['seq']}", entry["event"]]
    for key in sorted(entry):
        if key in ("seq", "event"):
            continue
        value = entry[key]
        if isinstance(value, list):
            value = "; ".join(str(item) for item in value)
        parts.append(f"{key}={value}")
    return textwrap.fill(" ".join(parts), width=80,
                         subsequent_indent="      ")
