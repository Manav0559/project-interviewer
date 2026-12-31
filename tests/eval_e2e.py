"""Whole interviews on answer set v1: the interviewer asks exactly the questions that the answers were written for.

  python3 tests/eval_e2e.py

Copilot mode, all six sample candidates, four styles. Each line shows per style the overall verdict, [the verdict of
each project] and the levels for ownership, understanding and design reasoning.
"""

import json
import os
import sys

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
from load import start_args
from interviewer.copilot import Copilot

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ans = {}
for part in ("a", "b"):
    ans.update(json.load(open(os.path.join(ROOT, "doc/eval/answers_%s.json" % part))))
qs = json.load(open(os.path.join(ROOT, "doc/eval/questions_for_answers.json")))
STYLES = ["genuine_fluent", "genuine_nervous", "reader", "bluffer"]
for i in range(1, 7):
    cid = "candidate_0%d" % i
    args = start_args(cid, mode="copilot")
    mine = [x for x in qs if x["candidate"] == cid]
    line = []
    for style in STYLES:
        cp = Copilot()
        cp.start(**args)
        for x in mine:
            cp.suggest()
            cp.asked(x["question"])
            cp.record(ans[x["id"]][style])
        r = cp.report()
        line.append(
            "%s:%s[%s]" % (style.split("_")[-1][:5], r["verdict"][:6], "".join(p["verdict"][0] for p in r["projects"]))
        )
        line[-1] += "/" + "".join(
            str(r["skills"][a]["level"] or "-") for a in ("ownership", "understanding", "design_reasoning")
        )
    print(cid[-2:], "  ".join(line))
