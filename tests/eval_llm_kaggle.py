"""Run each local model over answer sets v1-v3 on a T4 GPU and log its raw decisions (needs torch and transformers).

  EVAL_MODELS="Qwen/Qwen2.5-3B-Instruct|fp16" python3 tests/eval_llm_kaggle.py > llm.log

tools/make_colab_llm.py builds the notebook that runs it. The rules that combine a decision with the judge are applied
afterwards from the log (tests/eval_llm_combine.py), so the GPU run is needed only once.
Prints LLM lines (JSON: model, id, style, parsed decision, raw text, seconds) and MODEL lines (load time, peak VRAM,
resolved revision).
"""

import json
import os
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "tests"), ROOT]
from interviewer.judge import split_injection  # noqa: E402
from local_llm import LocalLLM  # noqa: E402

MODELS = [
    m.split("|")
    for m in os.environ.get(
        "EVAL_MODELS", "Qwen/Qwen2.5-3B-Instruct|fp16,Qwen/Qwen2.5-7B-Instruct|nf4,Qwen/Qwen2.5-1.5B-Instruct|fp16"
    ).split(",")
]
# v1 (tuning), v2 (blind, then tuning), v3 (measured once)
SETS = []
for name, qfile, afiles in (
    ("v1", "questions_for_answers.json", ("answers_a.json", "answers_b.json")),
    ("v2", "questions_v2.json", ("answers_v2_a.json", "answers_v2_b.json")),
    ("v3", "questions_v2.json", ("answers_v3_a.json", "answers_v3_b.json")),
):
    a = {}
    for f in afiles:
        path = os.path.join(ROOT, "doc/eval", f)
        if os.path.exists(path):
            a.update(json.load(open(path)))
    SETS.append((name, [q for q in json.load(open(os.path.join(ROOT, "doc/eval", qfile))) if q["id"] in a], a))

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
    print(
        "MODEL",
        json.dumps({"model": model_id, "quant": quant, "load_s": round(time.time() - t, 1), "revision": rev}),
        flush=True,
    )
    times = []
    for set_name, qs, ans in SETS:
        for q in qs:
            for style in ("genuine_fluent", "genuine_nervous", "reader", "bluffer"):
                text, _inj = split_injection(ans[q["id"]][style])
                t = time.time()
                dec, raw = llm.check(q["context"], q["question"], text)
                dt = time.time() - t
                times.append(dt)
                print(
                    "LLM",
                    json.dumps(
                        {
                            "set": set_name,
                            "model": model_id,
                            "id": q["id"],
                            "style": style,
                            "dec": dec,
                            "raw": raw[:400],
                            "s": round(dt, 2),
                        }
                    ),
                    flush=True,
                )
    print(
        "MODEL",
        json.dumps(
            {
                "model": model_id,
                "done": True,
                "mean_s": round(sum(times) / len(times), 2),
                "max_s": round(max(times), 2),
                "peak_vram_mib": round(torch.cuda.max_memory_allocated() / 2**20),
            }
        ),
        flush=True,
    )
    del llm
    import gc

    gc.collect()
