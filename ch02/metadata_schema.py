"""Validate clause metadata and decide which version applies.
Book: Chapter 2, section 2.5
Run: python3 ch02/metadata_schema.py
"""
from __future__ import annotations
import sys, yaml
from dataclasses import dataclass; from datetime import date
from pathlib import Path
CORPUS_FILE = Path(__file__).parent.parent / "corpus" / "clauses.yaml"
AUTHORITY_RANK = {"endorsement": 3, "policy": 2, "marketing_summary": 1, "faq": 1}
# region: schema
@dataclass
class ClauseMetadata:
    product: str
    version: str  # a string, never an integer year
    clause_id: str
    section: str
    heading: str
    doc_type: str
    authority: str
    status: str  # current or superseded: sold or not, not in force or not
    effective_from: date
    effective_to: date
    effective_from_int: int  # YYYYMMDD, for range checks
    effective_to_int: int; source_file: str; fictional: bool
    page_start: int; page_end: int

    def validate(self) -> None:
        assert isinstance(self.version, str), "version must be a string"
        assert self.effective_from_int == int(
            self.effective_from.strftime("%Y%m%d"))
        assert self.effective_to_int == int(self.effective_to.strftime("%Y%m%d"))
        assert self.authority in AUTHORITY_RANK
        assert self.status in ("current", "superseded")
        assert self.page_start <= self.page_end
# endregion
def load_corpus() -> dict:
    return yaml.safe_load(CORPUS_FILE.read_text(encoding="utf-8"))
# region: three-dates
def selling_windows(corpus: dict) -> dict[str, tuple[date, date]]:
    """Family Health selling windows, read from the document metadata."""
    return {d["version"]: (date.fromisoformat(d["effective_from"]),
            date.fromisoformat(d["effective_to"])) for d in corpus["documents"]
            if d["product"] == "family-health"
            and d["doc_type"] == "policy_wording"}
def version_on(day: date, windows: dict) -> str:
    for version, (start, end) in windows.items():
        if start <= day <= end:
            return version
    return "clarify: date outside every selling window"
def policy_year_end(start: date) -> date:
    day = 28 if (start.month, start.day) == (2, 29) else start.day
    return start.replace(year=start.year + 1, day=day)
def applicable_version(purchase_date: date | None, renewal_date: date | None,
                       treatment_date: date | None,
                       windows: dict | None = None) -> str:
    """Return the Family Health version, or say what is missing.
    One renewal at most: a later renewal is a missing date, not a guess."""
    if windows is None:
        windows = selling_windows(load_corpus())
    if purchase_date is None and renewal_date is None:
        return "clarify: missing purchase or renewal date"
    if purchase_date and renewal_date and renewal_date <= purchase_date:
        return "clarify: renewal date is not after the purchase date"
    if purchase_date and treatment_date and treatment_date < purchase_date:
        return "clarify: treatment date is before the purchase date"
    if renewal_date and treatment_date and treatment_date < renewal_date:
        if purchase_date is None:
            return "clarify: missing purchase date"
        start = purchase_date  # renewal day itself takes the new version
    else:
        start = renewal_date or purchase_date
    if treatment_date and treatment_date >= policy_year_end(start):
        return "clarify: after this policy year; missing renewal date"
    return version_on(start, windows)
# endregion

def demo() -> str:
    corpus = load_corpus()
    for clause in corpus["clauses"]:
        fields = {n: clause[n] for n in ClauseMetadata.__dataclass_fields__}
        for name in ("effective_from", "effective_to"):
            fields[name] = date.fromisoformat(clause[name])
        ClauseMetadata(**fields).validate()
    windows = selling_windows(corpus)
    for document in corpus["supporting_documents"]:
        assert document["authority"] in AUTHORITY_RANK and isinstance(document["requires_purchase"], bool)
        assert set(document["applies_to_versions"]) <= set(windows)
    clause = next(c for c in corpus["clauses"] if (c["product"], c["version"],
                  c["clause_id"]) == ("family-health", "2024", "4.1"))
    lines = [f"Validated {len(corpus['clauses'])} clauses and {len(corpus['supporting_documents'])} "
             "supporting documents: version is a string, int dates match, authority values known",
             "", "Three dates, one policyholder (bought 2023, renewed 2024):"]
    bought, renewed = date(2023, 3, 1), date(2024, 3, 1)
    cases = [("treatment 2023-11-10, before renewal", bought, renewed, date(2023, 11, 10)),
             ("treatment 2024-05-10, after renewal", bought, renewed, date(2024, 5, 10)),
             ("only a treatment date, 2024-05-10", None, None, date(2024, 5, 10)),
             ("no dates at all", None, None, None),
             ("treatment 2023-01-10, before purchase", bought, renewed, date(2023, 1, 10))]
    lines += [f"  {label}: {applicable_version(b, r, t, windows)}" for label, b, r, t in cases]
    faq = next(d for d in corpus["supporting_documents"] if d["doc_type"] == "faq")
    in_pool = "2024" in faq["applies_to_versions"]
    winner = "policy wording" if AUTHORITY_RANK[clause["authority"]] > AUTHORITY_RANK[faq["authority"]] else "faq"
    applies = faq["applies_to_versions"]
    lines += ["", f"Source conflict: the FAQ applies to {applies[0]}-{applies[-1]}, so it "
              f"enters the 2024 pool: {in_pool}. It says USD "
              f"{faq['key_facts']['annual_limit_usd_stated']:,}; 2024 §4.1 says USD "
              f"{clause['key_facts']['annual_limit_usd']:,}.",
              f"Authority decides: {winner} wins."]
    return "\n".join(lines) + "\n"
if __name__ == "__main__":
    output = demo()
    print(output, end="")
    if "--record" in sys.argv:
        path = Path(__file__).parent.parent / "recordings" / "ch02-metadata.txt"
        path.write_text(output, encoding="utf-8")
        print(f"[recorded to {path.name}]")
