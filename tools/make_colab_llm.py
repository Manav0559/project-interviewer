"""Build a Colab notebook that runs the local-model answer check on a T4 and scores it in place.

  python3 tools/make_colab_llm.py OUT.ipynb [--models "Qwen/Qwen2.5-3B-Instruct|fp16,..."]

Embeds the repository at HEAD (git archive) and the starter-kit candidates (bundles, resumes, build logs) as one
base64 zip. Cells: GPU check, unpack, install, tests/eval_llm_kaggle.py (raw decisions to llm.log, MODEL lines
printed), then tests/eval_llm_combine.py on sets v1, v2 and v3 (the pre-registered upgrade-only rule).
Only summary lines are printed, so the results can be read from the page.
"""

import argparse
import base64
import io
import json
import os
import subprocess
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ap = argparse.ArgumentParser()
ap.add_argument("out")
ap.add_argument("--models", default="Qwen/Qwen2.5-3B-Instruct|fp16,Qwen/Qwen2.5-1.5B-Instruct|fp16")
a = ap.parse_args()

buf = io.BytesIO()
arch = subprocess.run(
    ["git", "-C", str(ROOT), "archive", "--format=zip", "HEAD"], check=True, capture_output=True
).stdout
with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
    with zipfile.ZipFile(io.BytesIO(arch)) as src:
        for n in src.namelist():
            if not n.endswith("/") and not n.startswith("kit"):
                z.writestr(n, src.read(n))
    kit = (ROOT / "kit").resolve()
    for f in sorted((kit / "candidates").rglob("*")):
        if f.is_file():
            z.write(f, "kit/" + str(f.relative_to(kit)))
b64 = base64.b64encode(buf.getvalue()).decode()
sha = subprocess.run(
    ["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"], capture_output=True, text=True
).stdout.strip()


def code(src):
    return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": src}


cells = [
    {
        "cell_type": "markdown",
        "metadata": {},
        "source": "Answer-check model run on a T4 (code %s). Runtime -> T4 GPU, then Run all." % sha,
    },
    code("!nvidia-smi --query-gpu=name,memory.total --format=csv"),
    code(
        "import base64, io, zipfile, shutil\nshutil.rmtree('/content/ta', ignore_errors=True)\n"
        "zipfile.ZipFile(io.BytesIO(base64.b64decode('%s'))).extractall('/content/ta')\nprint('code %s')" % (b64, sha)
    ),
    code(
        "!pip -q install accelerate 2>&1 | tail -1\nimport transformers, torch; print(transformers.__version__, torch.__version__)"
    ),
    code(
        "%%%%bash\ncd /content/ta && git config --global user.email x@y && git config --global user.name x\n"
        "EVAL_MODELS='%s' python -u tests/eval_llm_kaggle.py > llm.log 2> llm.err; grep '^MODEL' llm.log | cut -c1-400; "
        "grep -c '^LLM' llm.log; tail -3 llm.err | cut -c1-300" % a.models
    ),
    code(
        "%%bash\ncd /content/ta && for s in v1 v2 v3; do python3 tests/eval_llm_combine.py llm.log --set $s 2>&1 | tail -14; done"
    ),
]
nb = {
    "nbformat": 4,
    "nbformat_minor": 5,
    "cells": cells,
    "metadata": {
        "accelerator": "GPU",
        "colab": {"gpuType": "T4"},
        "kernelspec": {"name": "python3", "display_name": "Python 3"},
    },
}
Path(a.out).write_text(json.dumps(nb))
print(a.out, os.path.getsize(a.out), "bytes; code", sha)
