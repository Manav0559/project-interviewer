"""Labelled job descriptions: is a vague one refused, and are the right skills extracted?

  python3 bonus/tests/eval_job_descriptions.py [job_descriptions.json]     (also _2.json and _3.json, same folder)

The table in bonus/EVALUATION.md shows the first run on each set; the code has changed since, so a run
today gives other numbers.
"""

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from bonus import jobdesc  # noqa: E402


def names(words):
    """The skills of labels, read with the same vocabulary; labels it does not know are returned separately."""
    known, unknown = set(), []
    for w in words:
        s = set(x[2] for x in jobdesc._candidates(w))
        known |= s
        if not s:
            unknown.append(w)
    return known, unknown


right = tp = fp = fn = swapped = 0
missing = []
cases = json.load(
    open(
        os.path.join(ROOT, "bonus", "tests", sys.argv[1] if len(sys.argv) > 1 else "job_descriptions.json"),
        encoding="utf-8",
    )
)
for c in cases:
    p = jobdesc.assess(c["text"])
    ok = p["refused"] == c["vague"]
    right += ok
    got = {k: set(s for r in p[k] for g in r["skills"] for s in g) for k in ("must", "nice")}
    want = {}
    for k in ("must", "nice"):
        want[k], u = names(c[k])
        missing += u
    if not c["vague"]:
        g, w = got["must"] | got["nice"], want["must"] | want["nice"]
        tp, fp, fn = tp + len(g & w), fp + len(g - w), fn + len(w - g)
        swapped += len((got["must"] & want["nice"] - want["must"]) | (got["nice"] & want["must"] - want["nice"]))
    else:
        g, w = set(), set()
    print(
        c["id"],
        "ok" if ok else "WRONG",
        "vague" if c["vague"] else "concrete",
        "extra:",
        sorted(g - w),
        "missed:",
        sorted(w - g),
        p["reasons"] if not ok else "",
    )
print(
    "decisions right %d of %d; skills precision %d/%d, recall %d/%d, must/nice swapped %d; labels outside the vocabulary: %s"
    % (right, len(cases), tp, tp + fp, tp, tp + fn, swapped, missing)
)
