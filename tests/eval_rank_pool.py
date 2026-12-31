"""Ranking and verdicts of one answer set on the present code.

  python3 tests/eval_rank_pool.py v16        # v2 ... v16

Part 1: the four roles of each candidate, ranked for the candidate's own job, with the input in five orders.
Part 2: all 24 interviews ranked together for the shared job of the starter kit (ranking/job_description.md). For every
pair of two DIFFERENT candidates it counts how often the first role stands above the second.
Interviews follow eval_set.py: nine turns, a suggestion without a written answer is replaced by a written question. The
number of replaced suggestions and of follow-ups among them is printed. Results are in doc/eval/RESULTS.md.
"""

import os
import random
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "tests"), ROOT]
from load import KIT, answer_set, start_args, written_interview  # noqa: E402

from interviewer.copilot import Copilot  # noqa: E402
from interviewer.ranking import rank_reports  # noqa: E402

SET = sys.argv[1] if len(sys.argv) > 1 else "v16"
STYLES = ("genuine_fluent", "genuine_nervous", "reader", "bluffer")
PAIRS = (
    ("genuine_fluent", "bluffer"),
    ("genuine_nervous", "bluffer"),
    ("genuine_fluent", "reader"),
    ("genuine_nervous", "reader"),
)
count = {"questions": 0, "replaced": 0, "follow_ups": 0}


def interview(cid, style, jd=None):
    cp = Copilot()
    cp.start(**start_args(cid, jd=jd, mode="ai_only"))
    return written_interview(cp, cid, style, qs, ans, count=count if jd is None else None)


def order(job, reports):
    return [x["candidate"] for x in rank_reports(job, reports)["ranking"]]


qs, ans = answer_set(SET)
cands = sorted({q["candidate"] for q in qs})

stable = last = above = 0
verdicts = {st: [] for st in STYLES}
for cid in cands:
    reports = [{"candidate": st, "report": interview(cid, st)} for st in STYLES]
    for r in reports:
        verdicts[r["candidate"]].append(r["report"]["verdict"])
    job = open(start_args(cid)["job_description"]["path"], encoding="utf-8").read()
    first = order(job, reports)
    rng = random.Random(0)
    stable += all(order(job, rng.sample(reports, 4)) == first for _ in range(5))
    last += first[-1] == "bluffer"
    above += min(first.index("genuine_fluent"), first.index("genuine_nervous")) < first.index("reader")
print(SET, "questions %(questions)d, replaced %(replaced)d, of these follow-ups %(follow_ups)d" % count)
for st in STYLES:
    print(" ", st, {v: verdicts[st].count(v) for v in ("Author", "Inconclusive", "Not Author")})
print(
    "  own job: same order %d, bluffer last %d, an author above the reader %d, of %d"
    % (stable, last, above, len(cands))
)

jd = os.path.join(KIT, "ranking", "job_description.md")
pool = [{"candidate": "%s/%s" % (c, st), "report": interview(c, st, jd)} for c in cands for st in STYLES]
place = {name: i for i, name in enumerate(order(open(jd, encoding="utf-8").read(), pool))}
for a, b in PAIRS:
    won = [place["%s/%s" % (c, a)] < place["%s/%s" % (d, b)] for c in cands for d in cands if c != d]
    print("  shared job: %s above %s in %d of %d" % (a, b, sum(won), len(won)))
