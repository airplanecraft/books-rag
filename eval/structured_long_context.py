"""Two appendix experiments, run after external review (2026-12-16).

1. Structured outputs: chapter 7 field extraction and chapter 10
   answer drafting re-run with an Ollama JSON-schema `format`
   instead of prompt-only JSON. Same questions, same evidence packs
   (chapter 10 packs are read from ch10/answers.json), same model,
   think off, temperature 0. Only the format constraint changes.
2. Long-context baseline: chapter 10 questions answered from the
   whole applicable wording pasted as evidence (no retrieval),
   same system prompt and citation check. Questions with no version
   named are asked, exactly as chapter 10 routed them.

This script lives in eval/ because it crosses chapters; chapter
directories still do not import each other.
Run: python3 eval/structured_long_context.py --record
Offline replay: OFFLINE=1 python3 eval/structured_long_context.py
"""
from __future__ import annotations
import json, os, sys, time, urllib.request
from pathlib import Path

ROOT = Path(__file__).parent.parent
RECORDING = ROOT / "recordings" / "eval-structured-long-context.txt"
if os.environ.get("OFFLINE") == "1":
    print(RECORDING.read_text(encoding="utf-8"), end=""); sys.exit(0)

sys.path.insert(0, str(ROOT / "ch07")); sys.path.insert(0, str(ROOT / "ch10"))
import yaml
import parse_question as pq
from answer_system import SYSTEM
from check import verify_answer
from scoring import measures

HOST = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434")
MODEL = os.environ.get("CHAT_MODEL", "qwen3:4b")
YEARS = ["2022", "2023", "2024", "2025", "2026"]
EXTRACT_SCHEMA = {"type": "object", "properties": {
    "product": {"type": ["string", "null"],
                "enum": ["family-health", "trip-safe", "home-guard", None]},
    "version": {"type": ["string", "null"], "enum": YEARS + [None]},
    "purchase_date": {"type": ["string", "null"]},
    "renewal_date": {"type": ["string", "null"]},
    "treatment_date": {"type": ["string", "null"]}},
    "required": ["product", "version", "purchase_date",
                 "renewal_date", "treatment_date"]}
ANSWER_SCHEMA = {"type": "object", "properties": {
    "version": {"type": "string", "enum": YEARS},
    "answer": {"type": "string"},
    "citations": {"type": "array", "items": {"type": "object",
        "properties": {
            "product": {"type": "string",
                        "enum": ["family-health", "trip-safe", "home-guard"]},
            "version": {"type": "string", "enum": YEARS},
            "clause_id": {"type": "string"},
            "page": {"type": "integer"}},
        "required": ["product", "version", "clause_id", "page"]}},
    "refused": {"type": "boolean"},
    "next_step": {"type": "string"}},
    "required": ["version", "answer", "citations", "refused", "next_step"]}


def chat(messages, fmt=None, num_ctx=2048):
    body = {"model": MODEL, "stream": False, "think": False,
            "messages": messages,
            "options": {"temperature": 0, "num_ctx": num_ctx}}
    if fmt is not None:
        body["format"] = fmt
    request = urllib.request.Request(
        HOST + "/api/chat", data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"})
    started = time.time()
    with urllib.request.urlopen(request, timeout=900) as reply:
        content = json.load(reply)["message"]["content"]
    return content, round(time.time() - started, 1)


def extract_schema(question):
    content, _ = chat([{"role": "system", "content": pq.PROMPT},
                       {"role": "user", "content": question}],
                      fmt=EXTRACT_SCHEMA)
    fields = json.loads(content)
    clean = {"product": fields.get("product")
             if fields.get("product") in pq.PRODUCTS.values() else None,
             "version": str(fields["version"]) if fields.get("version") else None}
    for key in ("purchase_date", "renewal_date", "treatment_date"):
        try:
            pq.as_date(fields.get(key)); clean[key] = fields.get(key)
        except (TypeError, ValueError):
            clean[key] = None
    return clean


def draft(question, pack, fmt=None, num_ctx=2048):
    evidence = "\n\n".join(
        f"[{i['label']}] {i['product']} {i['version']} "
        f"clause {i['clause_id']} page {i['page']}\n{i['text']}"
        for i in pack)
    content, seconds = chat(
        [{"role": "system", "content": SYSTEM},
         {"role": "user",
          "content": f"Evidence:\n{evidence}\n\nQuestion: {question}"}],
        fmt=fmt, num_ctx=num_ctx)
    try:
        parsed = json.loads(content)
        assert isinstance(parsed.get("citations"), list)
    except (ValueError, AssertionError):
        parsed = {"version": "", "answer": "", "citations": [],
                  "refused": False, "unparseable": True}
    return parsed, seconds


def route(record, draft_obj, pack, version):
    if draft_obj.get("unparseable"):
        failures = ["reply was not the structured shape"]
    else:
        failures = verify_answer(draft_obj, pack, version)
    if draft_obj.get("refused"):
        return "refused", failures
    return ("refused" if failures else "answered"), failures


def main():
    lines = [f"Model {MODEL}, think off, temperature 0. Baselines are "
             "the recorded chapter 7 / 10 runs; only the named change "
             "differs.", ""]
    # 1a. Extraction with schema.
    lines += pq.run(extract_schema,
                    "Extraction, JSON-schema format (chapter 7 cases):")
    lines.append("  recorded baseline, format=json only: "
                 "41 of 50 fields, 10 of 10 decisions")
    lines.append("")
    # Load chapter 10 records and gold.
    gold = yaml.safe_load((ROOT / "ch10" / "gold_subset.yaml").read_text())
    questions = {q["id"]: q for q in gold["questions"]}
    corpus = yaml.safe_load((ROOT / "corpus" / "clauses.yaml").read_text())
    pages = {(c["product"], str(c["version"]), str(c["clause_id"])):
             c["page_start"] for c in corpus["clauses"]}
    records = json.loads((ROOT / "ch10" / "answers.json").read_text())["records"]
    base = measures(questions, records, pages)

    def summarise(label, new_records, seconds):
        got = measures(questions, new_records, pages)
        lines.append(label)
        for key in ("citation_support", "number_precision",
                    "number_coverage", "version_declaration",
                    "answered_when_answerable", "refusal_stage_two"):
            lines.append(f"  {key:<26} {got[key][0]}/{got[key][1]}"
                         f"   (recorded {base[key][0]}/{base[key][1]})")
        lines.append(f"  draft seconds total {sum(seconds):.0f} "
                     f"over {len(seconds)} calls")
        return got

    # 1b. Answer drafting with schema, same packs.
    schema_records, secs = [], []
    for r in records:
        r = dict(r)
        if r["pack"]:
            version = r["version_read"] or "2024"
            d, s = draft(r["question"], r["pack"], fmt=ANSWER_SCHEMA)
            secs.append(s); r["draft"] = d
            r["route"], r["failures"] = route(r, d, r["pack"], version)
            print("schema", r["id"], r["stage"], r["route"], s, flush=True)
        schema_records.append(r)
    summarise("Answer drafting, JSON-schema format, chapter 10 packs:",
              schema_records, secs)
    lines.append("")
    # 2. Long-context baseline: whole applicable wording as evidence.
    lc_records, secs = [], []
    for r in records:
        r = dict(r)
        version = r["version_read"] or ("2024" if r["stage"] == 2 else "")
        if version:
            pack = [{"label": f"E{n + 1}", "product": c["product"],
                     "version": str(c["version"]),
                     "clause_id": str(c["clause_id"]),
                     "page": c["page_start"], "text": c["text"]}
                    for n, c in enumerate(corpus["clauses"])
                    if c["product"] == r["product"]
                    and str(c["version"]) == version]
            d, s = draft(r["question"], pack, num_ctx=8192)
            secs.append(s); r["pack"] = pack; r["draft"] = d
            r["route"], r["failures"] = route(r, d, pack, version)
            print("longctx", r["id"], r["stage"], r["route"], s,
                  f"pack={len(pack)}", flush=True)
        lc_records.append(r)
    summarise("Long-context baseline, whole wording, no retrieval:",
              lc_records, secs)
    lines.append("  note: citation check is weaker here - every clause "
                 "of the version is in the pack, so 'in pack' proves "
                 "less; citation_support still requires the expected "
                 "clause at the corpus page.")
    out = "\n".join(lines) + "\n"
    (ROOT / "eval" / "structured-long-context.json").write_text(
        json.dumps({"schema_records": schema_records,
                    "long_context_records": lc_records}, indent=1) + "\n")
    print(out, end="")
    if "--record" in sys.argv:
        RECORDING.write_text(out, encoding="utf-8")
        print(f"[recorded to {RECORDING.name}]")


if __name__ == "__main__":
    main()
