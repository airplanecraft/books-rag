# Chapter 13: When a new version lands: updates without breaking the past

| File | Listing | What it does | Run |
|---|---|---|---|
| update_index.py | none | Land the 2026 wording: candidate copy, upserts, status flips, probes, overlay, promotion | `python3 ch13/update_index.py` |
| regression_check.py | none | Gold regression old/new, the gate, bad-update drill, rollback | `python3 ch13/regression_check.py` |
| corpus.py | 13.1 | Before/new split of the corpus; deterministic point ids | imported by both scripts |
| store.py | 13.2 | Build, copy, upsert, flip status, delete, read points back | imported by both scripts |
| pack.py | 13.3 | Version-filtered dense ranking; endorsement overlay rule | imported by both scripts |
| scoring.py | 13.4 | Chapter 9 measures; the update gate | imported by regression_check.py |
| drills.py | none | Build the before/candidate pair; the labelled bad candidate | imported by both scripts |
| audit.py | none | Manifests, live pointer, append-only audit log | imported by both scripts |
| offline.py | none | Replay the two recorded runs, download nothing | `python3 ch13/offline.py` |

Key output: 108 points before, 132 after (24 upserted, 23 status
flips, 0 deleted); old gold recall@5 stays 39/41, new goes 0/9 to
8/9; the mislabelled Clause 4.1 fails the gate and rollback
restores the 2025 limit answer.

Needs Python 3.12, PyYAML 6.0.1, langchain-qdrant 1.2.0, and
qdrant-client 1.15.1 (`python3 -m pip install "pyyaml==6.0.1"
"langchain-qdrant==1.2.0" "qdrant-client==1.15.1"`). No model
downloads and no API key: clause vectors are chapter 5's cache and
question vectors are chapter 9's cache. Index versions, manifests,
the pointer, and audit logs are written under `workspace/`.
`OFFLINE=1` on either script replays its recording.

Exercises for this chapter are at the end of the chapter in the
book. Solutions are in `../solutions/ch13/`.
