"""Combine logged LLM decisions (from tests/eval_llm_kaggle.py) with the rule judge, upgrade-only, and report the bar.

  python3 tests/eval_llm_combine.py LOG [--set v1|v2|v3] [--model ID]

Rule (pre-registered in doc/eval/BAR.md): an answer the rules rated vague or partial moves up by
exactly one step (vague -> partial, partial -> strong) only if the model says specific AND correct and its
quoted evidence passes evidence_ok() of tests/local_llm.py (the phrase is in the code context and not in the question).
The model never lowers a rating, never touches none/dodge, and is never an input to Not Author.
"""

import argparse
import json
import os
import re
import sys
from collections import Counter, defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "tests"), ROOT]
from load import start_args
from interviewer.copilot import Copilot
from interviewer import judge as J
from local_llm import evidence_ok

ap = argparse.ArgumentParser()
ap.add_argument("log")
ap.add_argument("--set", default="v1")
ap.add_argument("--model", default=None)
a = ap.parse_args()
SETFILES = {
    "v1": ("questions_for_answers.json", ("answers_a.json", "answers_b.json")),
    "v2": ("questions_v2.json", ("answers_v2_a.json", "answers_v2_b.json")),
    "v3": ("questions_v2.json", ("answers_v3_a.json", "answers_v3_b.json")),
}
qfile, afiles = SETFILES[a.set]
qs = json.load(open(os.path.join(ROOT, "doc/eval", qfile)))
ans = {}
for f in afiles:
    ans.update(json.load(open(os.path.join(ROOT, "doc/eval", f))))
qs = [q for q in qs if q["id"] in ans]
dec = {}
models = Counter()
for line in open(a.log, errors="replace"):
    i = line.find("LLM {")
    if i < 0:
        continue
    d = json.loads(line[i + 4 :])
    if d.get("set", "v1") != a.set:
        continue
    models[d["model"]] += 1
    if a.model is None or d["model"] == a.model:
        dec[(d["model"], d["id"], d["style"])] = d["dec"]
STYLES = ("genuine_fluent", "genuine_nervous", "reader", "bluffer")
HISTORY = ("fix", "why", "team", "bulk", "span", "no_commits", "build")
UP = {"vague": "partial", "partial": "strong"}


def norm(t):
    return re.sub(r"[^a-z0-9]+", " ", (t or "").lower()).strip()


for model in sorted(m for m in models if a.model is None or m == a.model):
    res, same, ups = defaultdict(list), [], Counter()
    for cid in sorted({q["candidate"] for q in qs}):
        cp = Copilot()
        cp.start(**start_args(cid, mode="ai_only"))
        bank = {norm(b.text): b for b in cp.bank}
        for q in [x for x in qs if x["candidate"] == cid]:
            Q = bank.get(norm(q["question"])) or cp._own_question(q["question"])
            vocab = cp.vocab.get(Q.repo, set()) if Q.repo else set().union(*cp.vocab.values())
            got = {}
            for st in STYLES:
                text, _inj = J.split_injection(ans[q["id"]][st])
                qual = J.judge(
                    Q, ans[q["id"]][st], vocab, cp.absent.get(Q.repo, {}) if Q.repo else {}, cp.public
                ).quality
                d = dec.get((model, q["id"], st))
                if (
                    d
                    and qual in UP
                    and d.get("specific")
                    and d.get("correct")
                    and evidence_ok(d.get("evidence", ""), q["context"], q["question"])
                ):
                    qual = UP[qual]
                    ups[st] += 1
                got[st] = qual
                res[(st, "history" if Q.kind in HISTORY else "other")].append(qual)
                res[(st, "all")].append(qual)
            same.append(got["genuine_fluent"] == got["genuine_nervous"])
    f = lambda xs, ok: 100.0 * sum(x in ok for x in xs) / max(1, len(xs))
    print("== %s on set %s (%d decisions); upgrades by style: %s" % (model, a.set, models[model], dict(ups)))
    for name, v, ok in (
        (
            "1 genuine_fluent strong/partial >= 80%%",
            f(res[("genuine_fluent", "all")], ("strong", "partial")),
            lambda v: v >= 80,
        ),
        ("2 nervous same as fluent >= 85%%", 100.0 * sum(same) / max(1, len(same)), lambda v: v >= 85),
        ("3 reader strong on history <= 10%%", f(res[("reader", "history")], ("strong",)), lambda v: v <= 10),
        ("4 bluffer strong <= 5%%", f(res[("bluffer", "all")], ("strong",)), lambda v: v <= 5),
        ("5 bluffer strong/partial <= 15%%", f(res[("bluffer", "all")], ("strong", "partial")), lambda v: v <= 15),
    ):
        print("  %-42s %5.1f%%  %s" % (name % (), v, "PASS" if ok(v) else "FAIL"))
