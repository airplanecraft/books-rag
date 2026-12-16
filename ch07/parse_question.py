"""Read a question: product, version, and the three kinds of dates.
Book: Chapter 7, section 7.2
Run: python3 ch07/parse_question.py
"""
from __future__ import annotations
import json, os, re, sys, urllib.error, urllib.request, yaml
from datetime import date; from pathlib import Path
ROOT = Path(__file__).parent.parent; RECORDING = ROOT / "recordings" / "ch07-parse-question.txt"; HOST = os.environ.get("OLLAMA_HOST", "http://127.0.0.1:11434"); CHAT_MODEL = os.environ.get("CHAT_MODEL", "qwen3:4b")
PRODUCTS = {"family health": "family-health", "family policy": "family-health", "trip safe": "trip-safe", "home guard": "home-guard"}; MONTHS = {name: n for n, name in enumerate("january february march april may june july august september october november december".split(), start=1)}
CASES = [  # name, question, expected (product, version, purchase, renewal, treatment, decision)
 ("explicit", "My 2024 Family Health policy: how long is the waiting period?", ("family-health", "2024", None, None, None, "2024")),
 ("seam-after", "I bought Family Health on 2023-03-01, renewed on 2024-03-01, and was treated on 2024-05-10. What is my annual limit?", ("family-health", None, "2023-03-01", "2024-03-01", "2024-05-10", "2024")),
 ("seam-before", "I bought Family Health on 2023-03-01, renewed on 2024-03-01, and was treated on 2023-11-10. What was my annual limit?", ("family-health", None, "2023-03-01", "2024-03-01", "2023-11-10", "2023")),
 ("month-dates", "My Family Health policy started in March 2023 and I needed treatment in May 2023. Does the waiting period block me?", ("family-health", None, "2023-03", None, "2023-05", "2023")),
 ("treatment-only", "I have Family Health and was treated on 2024-05-10. What is my annual limit?", ("family-health", None, None, None, "2024-05-10", "ask")),
 ("missing", "How long is the waiting period on my Family Health policy?", ("family-health", None, None, None, None, "ask")),
 ("planted-number", "My 2024 Family Health policy has a 30 day illness waiting period, right?", ("family-health", "2024", None, None, None, "2024")),
 ("other-product", "Does my 2025 Trip Safe policy cover trip cancellation?", ("trip-safe", "2025", None, None, None, "2025")),
 ("relative-date", "I bought Family Health last month. How long is the waiting period?", ("family-health", None, None, None, None, "ask")),
 ("year-only", "I bought Family Health in 2022 and got flu two months later. Was I covered yet?", ("family-health", None, "2022", None, None, "2022"))]
# region: rules
def find_date(text: str, verbs: str) -> str | None:
    """Date near one kind of verb, or None. Relative dates match
    nothing: 'last month' is not a date the system can check."""
    near = rf"(?:{verbs})\b[^.]*?"
    match = re.search(near + r"(\d{4}-\d{2}-\d{2})", text)
    if match: return match.group(1)
    match = re.search(near + r"in ([a-z]+) (\d{4})", text)
    if match and match.group(1) in MONTHS:
        return f"{match.group(2)}-{MONTHS[match.group(1)]:02d}"
    match = re.search(near + r"in (\d{4})\b", text)
    return match.group(1) if match else None
def parse_rules(question: str) -> dict:
    """Deterministic extraction. A year is the version only when
    called one ('2024 policy'); planted numbers are not facts."""
    text = question.lower()
    product = next((v for words, v in PRODUCTS.items() if words in text), None)
    version = re.search(r"\b(20\d{2})\s+(?:family|trip|home|policy|"
                        r"version|wording)\b|\b(?:version|wording)\s+(20\d{2})\b", text)
    return {"product": product,
            "version": (version.group(1) or version.group(2)) if version else None,
            "purchase_date": find_date(text, "bought|took out|purchased|started|joined"),
            "renewal_date": find_date(text, "renewed"),
            "treatment_date": find_date(text, "treated|treatment")}
# endregion
def selling_windows(product: str) -> dict[str, tuple[date, date]]:
    corpus = yaml.safe_load((ROOT / "corpus" / "clauses.yaml").read_text("utf-8")); return {d["version"]: (date.fromisoformat(d["effective_from"]), date.fromisoformat(d["effective_to"])) for d in corpus["documents"] if d["product"] == product and d["doc_type"] == "policy_wording"}
def as_date(value: str | None) -> date | None: return date.fromisoformat(value + "-01-01" if len(value) == 4 else value + "-01" if len(value) == 7 else value) if value else None
# region: decide
def decide(fields: dict) -> str:
    """Applicable version, or 'ask: ...' naming what is missing.
    Chapter 2's date logic decides; extraction never guesses."""
    if not fields["product"]: return "ask: which product?"
    windows = selling_windows(fields["product"])
    purchase, renewal, treatment = (as_date(fields[k]) for k in
        ("purchase_date", "renewal_date", "treatment_date"))
    derived = None
    if purchase or renewal:
        start = renewal if renewal and (not treatment
                                        or treatment >= renewal) else purchase
        if treatment and purchase and treatment < purchase:
            return "ask: treatment is before the purchase date"
        derived = next((v for v, (a, b) in windows.items() if a <= start <= b), None)
        if derived is None: return "ask: date outside every selling window"
    explicit = fields["version"]
    if explicit and explicit not in windows:
        return f"ask: no {fields['product']} version {explicit} in the corpus"
    if explicit and derived and explicit != derived:
        return f"ask: version {explicit} disagrees with the dates ({derived})"
    return explicit or derived or \
        "ask: which version, or when was the policy bought or renewed?"
# endregion
# region: model
PROMPT = """Extract fields from one insurance question. Reply with one JSON object, no other text,
keys exactly: product, version, purchase_date, renewal_date, treatment_date.
product: family-health, trip-safe, home-guard, or null. version: policy version
year as a string, only when called the version or a year policy, else null; a
year inside a date is not a version. Dates ISO yyyy-mm-dd, yyyy-mm for a
month only, yyyy for a year only, else null. Relative dates such as last month are null. Never guess."""
def parse_model(question: str) -> dict:
    """Qwen3-4B proposes fields; code validates, decide() decides."""
    body = json.dumps({"model": CHAT_MODEL, "stream": False, "think": False,
        "format": "json", "options": {"temperature": 0, "num_ctx": 2048},
        "messages": [{"role": "system", "content": PROMPT},
                     {"role": "user", "content": question}]}).encode()
    request = urllib.request.Request(HOST + "/api/chat", data=body,
                                     headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=600) as reply:
        fields = json.loads(json.load(reply)["message"]["content"])
    clean = {"product": fields.get("product")
             if fields.get("product") in PRODUCTS.values() else None,
             "version": str(fields["version"]) if fields.get("version") else None}
    for key in ("purchase_date", "renewal_date", "treatment_date"):
        try: as_date(fields.get(key)); clean[key] = fields.get(key)
        except (TypeError, ValueError): clean[key] = None
    return clean
# endregion
def score(fields: dict, expected: tuple) -> tuple[int, bool]:
    got = tuple(fields[k] for k in ("product", "version", "purchase_date", "renewal_date", "treatment_date")); return sum(g == e for g, e in zip(got, expected)), decide(fields).split(":")[0] == expected[5]
def run(reader, label: str) -> list[str]:
    lines, fields_ok, decisions_ok = [label], 0, 0
    for name, question, expected in CASES:
        fields = reader(question); ok, decided = score(fields, expected); fields_ok += ok; decisions_ok += decided
        mark = "" if decided and ok == 5 else "   <-- differs"; lines.append(f"  {name:<15} -> {decide(fields)}{mark}")
        if mark:
            keys = ("product", "version", "purchase_date", "renewal_date", "treatment_date"); wrong = [f"{k}={fields[k]} (expected {e})" for k, e in zip(keys, expected) if fields[k] != e]; lines.append("      wrong fields: " + "; ".join(wrong))
    lines.append(f"  score: {fields_ok} of {5 * len(CASES)} fields, {decisions_ok} of {len(CASES)} decisions"); return lines
def demo() -> str:
    lines = ["Ten questions, read two ways. Expected fields are fixed in the script;", "both readers are scored against them.", ""]
    lines += run(parse_rules, "Rules first (deterministic, no model):") + [""]
    try: lines += run(parse_model, f"Model second ({CHAT_MODEL}, think off, temperature 0):")
    except (urllib.error.URLError, TimeoutError) as error:
        lines += [f"Model second: cannot reach Ollama at {HOST} ({error})", "  start Ollama, then: ollama pull qwen3:4b", "  the rules above still ran; the model is a comparison"]
    lines += ["", "Missing version or dates asks back. It never defaults to the newest", "version, and never trusts a planted number."]; return "\n".join(lines) + "\n"
if __name__ == "__main__":
    if os.environ.get("OFFLINE") == "1": print(RECORDING.read_text(encoding="utf-8"), end="")
    else:
        output = demo(); print(output, end="")
        if "--record" in sys.argv:
            RECORDING.parent.mkdir(parents=True, exist_ok=True); RECORDING.write_text(output, encoding="utf-8"); print(f"[recorded to {RECORDING.name}]")
