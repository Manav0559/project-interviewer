"""End-to-end AI-only interviews where the candidate answers with the independently written answers.

A question outside the exported set gets the same style's answer to the closest exported question of the same
project (a follow-up gets the answer to its base question), so every reply is in the persona's own words.
"""
import json, os, sys
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
from load import start_args
from interviewer.copilot import Copilot
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ans = {}
for part in ("a", "b"):
    ans.update(json.load(open(os.path.join(ROOT, "doc/eval/answers_%s.json" % part))))
qs = json.load(open(os.path.join(ROOT, "doc/eval/questions_for_answers.json")))
by_text = {(x["candidate"], x["question"]): x["id"] for x in qs}
STYLES = ["genuine_fluent", "genuine_nervous", "reader", "bluffer"]
for i in range(1, 7):
    cid = "candidate_0%d" % i
    args = start_args(cid, mode="copilot")
    mine = [x for x in qs if x["candidate"] == cid]
    line = []
    for style in STYLES:
        cp = Copilot(); cp.start(**args)
        for x in mine:                       # the interviewer asks exactly the questions the answers were written for
            cp.suggest()
            cp.asked(x["question"])
            cp.record(ans[x["id"]][style])
        r = cp.report()
        line.append("%s:%s[%s]" % (style.split("_")[-1][:5], r["verdict"][:6],
                                   "".join(p["verdict"][0] for p in r["projects"])))
        line[-1] += "/" + "".join(str(r["skills"][a]["level"] or "-") for a in ("ownership", "understanding", "design_reasoning"))
    print(cid[-2:], "  ".join(line))
