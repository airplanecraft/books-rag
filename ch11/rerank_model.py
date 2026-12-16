"""The reranker model: load it, score pairs, build the cache.
Book: Chapter 11, section 11.5
Run: python3 ch11/rerank.py
"""
from __future__ import annotations
import json, os, sys, time
from datetime import datetime, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from hybrid_search import candidates
CACHE = Path(__file__).parent / "rerank-scores.json"
MODEL = os.environ.get("RERANK_MODEL", "Qwen/Qwen3-Reranker-0.6B")
INSTRUCTION = ("Given a question about a specific insurance "
               "policy version, rank clauses that answer it.")

# region: rerank
def load_model(dtype: str):
    """Qwen3-Reranker-0.6B on CPU. The instruction tells the
    model what ranking means here; it decides no version."""
    import torch
    from sentence_transformers import CrossEncoder
    kinds = {"bf16": torch.bfloat16, "fp32": torch.float32}
    return CrossEncoder(MODEL, device="cpu",
                        prompts={"insurance": INSTRUCTION},
                        model_kwargs={"dtype": kinds[dtype]})

def score_pairs(model, question: str,
                chunks: list[dict]) -> tuple[list[float], float]:
    """One score per (question, chunk) pair, read together.
    Returns the scores and the wall-clock seconds they took."""
    pairs = [(question, chunk["text"]) for chunk in chunks]
    start = time.time()
    scores = model.predict(pairs, prompt_name="insurance",
                           show_progress_bar=False)
    return [round(float(s), 6) for s in scores], time.time() - start
# endregion

def build_cache() -> dict:
    """Probe BF16 against fp32, keep the faster, score all 50
    questions plus the contrast. Runs only with no cache; the
    cache then carries scores and latencies for offline runs."""
    questions, runs, contrast = candidates()
    probe_chunks = runs["hybrid"][0][:10]
    probe, models = {}, {}
    for dtype in ("bf16", "fp32"):
        model = load_model(dtype)
        score_pairs(model, questions[0]["question_en"],
                    probe_chunks[:2])  # warm-up, untimed
        _, seconds = score_pairs(model,
                                 questions[0]["question_en"],
                                 probe_chunks)
        probe[dtype] = round(seconds, 3)
        models[dtype] = model
        print(f"probe {dtype}: {seconds:.3f} s", flush=True)
    dtype = min(probe, key=probe.get)
    model = models.pop(dtype)
    del models
    cache = {"model": MODEL, "instruction": INSTRUCTION,
             "dtype": dtype, "probe_seconds_top10": probe,
             "probe_question": questions[0]["id"],
             "recorded_at": datetime.now(timezone.utc)
             .strftime("%Y-%m-%dT%H:%M:%SZ"),
             "machine": "shared CPU, no GPU; latencies are this "
                        "machine's, not a promise",
             "questions": {}, "contrast": {}}
    for question, hits in zip(questions, runs["hybrid"]):
        scores, seconds = score_pairs(
            model, question["question_en"], hits[:10])
        cache["questions"][question["id"]] = {
            "scores": scores, "seconds": round(seconds, 3)}
        print(question["id"], f"{seconds:.2f} s", flush=True)
    g001 = next(q for q in questions if q["id"] == "G001")
    scores, seconds = score_pairs(model, g001["question_en"],
                                  contrast)
    cache["contrast"] = {"question": "G001", "scores": scores,
                         "seconds": round(seconds, 3)}
    CACHE.write_text(json.dumps(cache, indent=1), encoding="utf-8")
    return cache
