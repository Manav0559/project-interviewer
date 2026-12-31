"""Answer set v1 (54 questions, 4 styles) through the answer judge, against the pre-registered bar in doc/eval/BAR.md.

  python3 tests/eval_judge.py [-v]     -v also prints the rating of every answer

It overwrites doc/eval/judge_results.json. The "tune" and "hold" lines split the candidates, but both parts were
looked at during tuning (see doc/eval/RESULTS.md).
"""

import json
import os
import sys

sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
from load import start_args
from interviewer.copilot import Copilot
from interviewer import judge as J

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ans = {}
for part in ("a", "b"):
    ans.update(json.load(open(os.path.join(ROOT, "doc/eval/answers_%s.json" % part))))
qs = json.load(open(os.path.join(ROOT, "doc/eval/questions_for_answers.json")))
HIST = ("fix", "why", "bulk", "team", "span", "no_commits")
cps, rows = {}, []
for q in qs:
    cid, qid = q["id"].split("/")
    if cid not in cps:
        cp = Copilot()
        cp.start(**start_args(cid, mode="ai_only"))
        cps[cid] = cp
    cp = cps[cid]
    Q = next((x for x in cp.bank if x.text == q["question"]), None)
    if Q is None:  # the bank changed since the answers were written: judge it as the interviewer's own question
        Q = cp._own_question(q["question"])
        Q.kind = next((x.kind for x in cp.bank if x.id == qid), Q.kind)
    vocab = cp.vocab.get(Q.repo, set()) if Q.repo else set()
    absent = cp.absent.get(Q.repo, {}) if Q.repo else {}
    r = {"id": q["id"], "kind": Q.kind, "area": Q.area}
    for style, text in sorted(ans[q["id"]].items()):
        j = J.judge(Q, text, vocab, absent, cp.public)
        r[style] = j.quality
        r[style + "_lv"] = j.level
        r[style + "_why"] = (j.matched + j.grounded)[:5]
    rows.append(r)


def pct(n, d):
    return 100.0 * n / max(1, d)


N = len(rows)
gf = sum(r["genuine_fluent"] in ("strong", "partial") for r in rows)
same = sum(r["genuine_fluent"] == r["genuine_nervous"] for r in rows)
hist = [r for r in rows if r["kind"].split("_")[0] in HIST]
rd = sum(r["reader"] == "strong" for r in hist)
bs = sum(r["bluffer"] == "strong" for r in rows)
bsp = sum(r["bluffer"] in ("strong", "partial") for r in rows)
res = [
    ("1 genuine_fluent strong/partial >= 80%", pct(gf, N), pct(gf, N) >= 80),
    ("2 nervous same as fluent >= 85%", pct(same, N), pct(same, N) >= 85),
    ("3 reader strong on history <= 10%% (n=%d)" % len(hist), pct(rd, len(hist)), pct(rd, len(hist)) <= 10),
    ("4 bluffer strong <= 5%", pct(bs, N), pct(bs, N) <= 5),
    ("5 bluffer strong/partial <= 15%", pct(bsp, N), pct(bsp, N) <= 15),
]


def split(name, fn):
    for part, cs in (
        ("tune c1-3", ("candidate_01", "candidate_02", "candidate_03")),
        ("hold c4-6", ("candidate_04", "candidate_05", "candidate_06")),
    ):
        sub = [r for r in rows if r["id"].split("/")[0] in cs]
        print("   %s %s: %.1f%%" % (name, part, fn(sub)))


for name, v, ok in res:
    print("%-45s %5.1f%%  %s" % (name, v, "PASS" if ok else "FAIL"))
split("1", lambda R: pct(sum(r["genuine_fluent"] in ("strong", "partial") for r in R), len(R)))
split("2", lambda R: pct(sum(r["genuine_fluent"] == r["genuine_nervous"] for r in R), len(R)))
split(
    "3",
    lambda R: pct(
        sum(r["reader"] == "strong" for r in R if r["kind"].split("_")[0] in HIST),
        sum(1 for r in R if r["kind"].split("_")[0] in HIST),
    ),
)
split("5", lambda R: pct(sum(r["bluffer"] in ("strong", "partial") for r in R), len(R)))
if "-v" in sys.argv:
    for r in rows:
        print(
            "%-18s %-10s F=%-7s N=%-7s R=%-7s B=%-7s | F%s N%s"
            % (
                r["id"],
                r["kind"],
                r["genuine_fluent"],
                r["genuine_nervous"],
                r["reader"],
                r["bluffer"],
                r["genuine_fluent_why"],
                r["genuine_nervous_why"],
            )
        )
json.dump(rows, open(os.path.join(ROOT, "doc/eval/judge_results.json"), "w"), indent=1)
