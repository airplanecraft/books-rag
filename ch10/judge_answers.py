"""A model judges recorded answers; the machine check decides.
Book: Chapter 10, section 10.6
Run: python3 ch10/judge_answers.py
"""
from __future__ import annotations
import os, sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
RECORDING = ROOT / "recordings" / "ch10-judge-answers.txt"
if __name__ == "__main__" and os.environ.get("OFFLINE") == "1":
    print(RECORDING.read_text(encoding="utf-8"), end=""); sys.exit(0)

import json, re, textwrap
sys.path.insert(0, str(Path(__file__).parent))
from answer_system import CHAT_MODEL, post
from scoring import citation_verdict, drafted, load_all

HERE = Path(__file__).parent
PROMPT = ("You judge one insurance answer. Reply with one JSON object, "
          'no other text: {"supported": true or false, "reason": "..."}. '
          "supported is true only if every claim in the answer is backed "
          "by the clause text shown. Judge the backing, not the style.")


# region: judge
def judge_one(record: dict) -> dict:
    """One judging call. The judge sees the question, the drafted
    answer, and the cited clause texts from the pack. It does not
    see the gold answer key: that is what it is being compared to."""
    cited = []
    for citation in record["draft"].get("citations") or []:
        for item in record["pack"]:
            if (str(item["clause_id"]) == str(citation.get("clause_id"))
                    and str(item["version"]) == str(citation.get("version"))):
                cited.append(f"Clause {item['clause_id']} "
                             f"({item['version']}):\n{item['text']}")
    body = {"model": CHAT_MODEL, "stream": False, "think": False,
            "messages": [{"role": "system", "content": PROMPT},
                         {"role": "user", "content":
                          f"Question: {record['question']}\n\n"
                          f"Answer: {record['draft'].get('answer', '')}\n\n"
                          + "\n\n".join(cited or ["No clause was cited."])}],
            "options": {"temperature": 0, "num_ctx": 2048}}
    reply = post("/api/chat", body)["message"]["content"]
    cleaned = re.sub(r"^```(?:json)?|```$", "", reply.strip(), flags=re.M)
    try:
        parsed = json.loads(cleaned)
        reason = str(parsed.get("reason", ""))
        if len(reason) > 150:
            reason = reason[:150].rsplit(" ", 1)[0] + "..."
        return {"supported": bool(parsed["supported"]), "reason": reason}
    except (ValueError, KeyError, TypeError):
        return {"supported": None, "reason": "judge reply was not JSON"}
# endregion


def machine_supported(record: dict, questions: dict, pages: dict) -> bool:
    citations = record["draft"].get("citations") or []
    return bool(citations) and all(
        citation_verdict(c, questions[record["id"]], record, pages)
        == "supported" for c in citations) and not record["failures"]


def demo() -> str:
    questions, records, pages = load_all()
    sample = drafted(records)[::3][:8]
    lines = [f"Judge: {CHAT_MODEL} (think false, temperature 0), the same "
             "model that drafted.",
             f"Sample: every third drafted answer, {len(sample)} of "
             f"{len(drafted(records))}.", ""]
    judged, agree = [], 0
    for record in sample:
        verdict = judge_one(record)
        machine = machine_supported(record, questions, pages)
        same = verdict["supported"] == machine
        agree += same
        judged.append({"id": record["id"], "judge": verdict,
                       "machine_supported": machine, "agree": same})
        lines.append(f"{record['id']} judge "
                     f"{'supported' if verdict['supported'] else 'unsupported'}; "
                     f"machine {'supported' if machine else 'unsupported'}"
                     f"{'' if same else '   <-- disagree'}")
        lines += textwrap.wrap(f"judge said: {verdict['reason']}", 88,
                               initial_indent="  ", subsequent_indent="  ")
    (HERE / "judge.json").write_text(json.dumps(
        {"judge_model": CHAT_MODEL, "sample_rule": "every third drafted answer",
         "judged": judged}, indent=1) + "\n", encoding="utf-8")
    lines += ["", f"Agreement: {agree} of {len(sample)}. The judge flags; "
              "the machine check and a human decide."]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    output = demo(); print(output, end="")
    if "--record" in sys.argv:
        RECORDING.parent.mkdir(parents=True, exist_ok=True)
        RECORDING.write_text(output, encoding="utf-8")
        print(f"[recorded to {RECORDING.name}]")
