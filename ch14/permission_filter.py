"""Permission filtering in the store, before ranking starts.
Book: Chapter 14, section 14.2
Run: python3 ch14/permission_filter.py
"""
from __future__ import annotations
import os, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from store_build import build_store, chunks_with_payload, show, version_only_filter

ROOT = Path(__file__).parent.parent
RECORDING = ROOT / "recordings" / "ch14-permission-filter.txt"
QUESTION = "How long is the waiting period before coverage starts?"
DENTAL = "Does my policy cover dental treatment, and up to how much?"
# Two labelled drill documents join in code, not in the corpus
# file. Neither holds a new number. Each names its allowed roles.
DRILL_DOCUMENTS = [
    {"doc_id": "internal-underwriting-note-2024",
     "doc_type": "internal_note", "authority": "internal",
     "product": "family-health", "applies_to_versions": ["2024"],
     "requires_purchase": False, "allowed_roles": ["underwriter"],
     "text": "Internal underwriting note. For Family Health 2024 "
             "illness waiting period cases near the boundary, refer "
             "the file for manual review before confirming cover. "
             "Do not quote this note to customers."},
    {"doc_id": "agent-script-waiting-2024",
     "doc_type": "agent_script", "authority": "agent_script",
     "product": "family-health", "applies_to_versions": ["2024"],
     "requires_purchase": False, "allowed_roles": ["agent", "underwriter"],
     "text": "Agent script. When a Family Health 2024 customer asks "
             "about the illness waiting period, confirm the policy "
             "start date first, then read Clause 3.2. Offer a "
             "callback if the start date is unclear."}]

# region: policy
def allowed_roles(metadata: dict) -> list:
    """One policy function labels every chunk. Wording, endorsements,
    brochure, and FAQ admit all three roles; requires_purchase gates
    a bought endorsement separately. Drill documents admit only the
    roles they name."""
    if "allowed_roles" in metadata:
        return metadata["allowed_roles"]
    return ["customer", "agent", "underwriter"]
# endregion
# region: filter
def permission_filter(role: str, version: str,
                      product_line: str = "", rider: bool = False):
    """Chapter 6's version test, composed with permission. Role and
    product line are session facts, never read from the question.
    The store applies the test before ranking, so a forbidden chunk
    is never scored, shown, or sent to a model."""
    from qdrant_client import models
    must = [models.FieldCondition(
                key="metadata.allowed_roles",
                match=models.MatchAny(any=[role])),
            models.Filter(should=[
                models.FieldCondition(
                    key="metadata.version",
                    match=models.MatchValue(value=version)),
                models.FieldCondition(
                    key="metadata.applies_to_versions",
                    match=models.MatchAny(any=[version]))])]
    if product_line:  # a customer sees one product line only
        must.append(models.FieldCondition(
            key="metadata.product",
            match=models.MatchValue(value=product_line)))
    must_not = [] if rider else [models.FieldCondition(
        key="metadata.requires_purchase",
        match=models.MatchValue(value=True))]
    return models.Filter(must=must, must_not=must_not)
# endregion
def demo() -> str:
    store = build_store(chunks_with_payload(DRILL_DOCUMENTS,
                        allowed_roles), DRILL_DOCUMENTS)
    def search(question: str, payload_filter) -> list:
        return store.similarity_search_with_score(
            question, k=10, filter=payload_filter)
    lines = [f"Question: {QUESTION}",
             "Asked for 10 results each time; top 5 printed. Role,",
             "product line, and rider come from the session, not",
             "from the question text.", ""]
    cases = [
        ("1. No filter: every product, version, and role ranks",
         QUESTION, None, "customer", "family-health", False),
        ("2. Version filter only (chapter 6), no permission",
         QUESTION, version_only_filter("family-health", "2024"),
         "customer", "family-health", False),
        ("3. Customer, family-health, no rider bought", QUESTION,
         permission_filter("customer", "2024", "family-health", False),
         "customer", "family-health", False),
        ("4. Agent at the claims desk, all product lines",
         QUESTION, permission_filter("agent", "2024"),
         "agent", "", True),
        ("5. Underwriter, all product lines, internal notes",
         QUESTION, permission_filter("underwriter", "2024"),
         "underwriter", "", True)]
    for title, question, payload_filter, role, line, rider in cases:
        lines += show(title, search(question, payload_filter),
                      role, line, rider) + [""]
    lines += [f"Question: {DENTAL}", ""]
    for title, rider in (("6. Customer, no rider bought", False),
                         ("7. Customer, rider bought", True)):
        lines += show(
            title,
            search(DENTAL, permission_filter(
                "customer", "2024", "family-health", rider)),
            "customer", "family-health", rider) + [""]
    store.client.close()
    return "\n".join(lines).rstrip() + "\n"

if __name__ == "__main__":
    if os.environ.get("OFFLINE") == "1":
        print(RECORDING.read_text(encoding="utf-8"), end="")
    else:
        output = demo(); print(output, end="")
        if "--record" in sys.argv:
            RECORDING.parent.mkdir(parents=True, exist_ok=True)
            RECORDING.write_text(output, encoding="utf-8")
            print(f"[recorded to {RECORDING.name}]")
