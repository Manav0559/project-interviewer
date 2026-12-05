"""Kaggle T4 job: run each candidate model over the independently written answers and log raw decisions.

Combination rules are evaluated locally from the log (tests/eval_llm_combine.py), so the T4 run is done once.
Prints LLM lines (JSON): model, id, style, parsed decision, raw text, seconds; and MODEL lines with load time,
VRAM and the resolved revision.
"""
import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from interviewer.judge import split_injection  # noqa: E402
from interviewer.llm import LocalLLM  # noqa: E402

MODELS = [m.split("|") for m in os.environ.get("EVAL_MODELS", "Qwen/Qwen2.5-3B-Instruct|fp16,Qwen/Qwen2.5-7B-Instruct|nf4,Qwen/Qwen2.5-1.5B-Instruct|fp16").split(",")]
qs = json.load(open(os.path.join(ROOT, "doc/eval/questions_for_answers.json")))
ans = {}
for part in ("a", "b"):
    ans.update(json.load(open(os.path.join(ROOT, "doc/eval/answers_%s.json" % part))))

for model_id, quant in MODELS:
    import torch
    torch.cuda.empty_cache()
    torch.cuda.reset_peak_memory_stats()
    t = time.time()
    try:
        llm = LocalLLM(model_id, quant=None if quant == "fp16" else quant)
    except Exception as exc:
        print("MODEL", json.dumps({"model": model_id, "error": str(exc)[:300]}), flush=True)
        continue
    try:
        from huggingface_hub import model_info
        rev = model_info(model_id).sha
    except Exception:
        rev = None
    print("MODEL", json.dumps({"model": model_id, "quant": quant, "load_s": round(time.time() - t, 1), "revision": rev}), flush=True)
    times = []
    for q in qs:
        for style in ("genuine_fluent", "genuine_nervous", "reader", "bluffer"):
            text, _inj = split_injection(ans[q["id"]][style])
            t = time.time()
            dec, raw = llm.check(q["context"], q["question"], text)
            dt = time.time() - t
            times.append(dt)
            print("LLM", json.dumps({"model": model_id, "id": q["id"], "style": style, "dec": dec, "raw": raw[:400], "s": round(dt, 2)}), flush=True)
    print("MODEL", json.dumps({"model": model_id, "done": True, "mean_s": round(sum(times) / len(times), 2), "max_s": round(max(times), 2),
                               "peak_vram_mib": round(torch.cuda.max_memory_allocated() / 2 ** 20)}), flush=True)
    del llm
    import gc
    gc.collect()
