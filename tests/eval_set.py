"""One answer set: the answer judge and whole interviews.

  python3 tests/eval_set.py v16        # v2 ... v16: doc/eval/answers_<set>_a.json and _b.json (default v3)

The questions are the question bank in doc/eval/questions_v2.json. Results are in doc/eval/RESULTS.md.
Part 1: rating of every answer by style, against the bar in doc/eval/BAR.md.
Part 2: interviews of 9 turns that follow the copilot's own suggestions (a suggestion without a written answer is
replaced by the first unasked written question of the same project), then the verdicts.
"""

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

SET = sys.argv[1] if len(sys.argv) > 1 else "v3"
qs = json.load(open(os.path.join(ROOT, "doc/eval/questions_v2.json")))
ans = {}
for part in ("a", "b"):
    p = os.path.join(ROOT, "doc/eval/answers_%s_%s.json" % (SET, part))
    if os.path.exists(p):
        ans.update(json.load(open(p)))
qs = [q for q in qs if q["id"] in ans]


def norm(t):
    """Question text without punctuation differences (an evaluation lookup fix, not a rule change)."""
    return re.sub(r"[^a-z0-9]+", " ", (t or "").lower()).strip()


STYLES = ("genuine_fluent", "genuine_nervous", "reader", "bluffer")
HISTORY = ("fix", "why", "team", "bulk", "span", "no_commits", "build")

# ---- part 1
res = defaultdict(list)  # (style, kind-group) -> qualities
same = []
for cid in sorted({q["candidate"] for q in qs}):
    cp = Copilot()
    cp.start(**start_args(cid, mode="ai_only"))
    bank = {norm(b.text): b for b in cp.bank}
    for q in [x for x in qs if x["candidate"] == cid]:
        Q = bank.get(norm(q["question"])) or cp._bank_question(q["question"]) or cp._own_question(q["question"])
        got = {}
        vocab = (
            cp.vocab_for(Q)
            if hasattr(cp, "vocab_for")
            else (cp.vocab.get(Q.repo, set()) if Q.repo else set().union(*cp.vocab.values()))
        )
        absent = cp.absent.get(Q.repo, {}) if Q.repo else {}
        for st in STYLES:
            j = J.judge(Q, ans[q["id"]][st], vocab, absent, cp.public)
            got[st] = j.quality
            res[(st, "history" if Q.kind in HISTORY else "other")].append(j.quality)
            res[(st, "all")].append(j.quality)
        same.append(got["genuine_fluent"] == got["genuine_nervous"])


def frac(xs, ok):
    return 100.0 * sum(x in ok for x in xs) / max(1, len(xs))


print("answers judged: %d questions x 4 styles" % len(qs))
for st in STYLES:
    a = res[(st, "all")]
    print("  %-16s %s" % (st, dict(Counter(a))))
rows = [
    (
        "1 genuine_fluent strong/partial >= 80%",
        frac(res[("genuine_fluent", "all")], ("strong", "partial")),
        lambda v: v >= 80,
    ),
    ("2 nervous same as fluent >= 85%", 100.0 * sum(same) / max(1, len(same)), lambda v: v >= 85),
    (
        "3 reader strong on history <= 10%% (n=%d)" % len(res[("reader", "history")]),
        frac(res[("reader", "history")], ("strong",)),
        lambda v: v <= 10,
    ),
    ("4 bluffer strong <= 5%", frac(res[("bluffer", "all")], ("strong",)), lambda v: v <= 5),
    ("5 bluffer strong/partial <= 15%", frac(res[("bluffer", "all")], ("strong", "partial")), lambda v: v <= 15),
]
for name, v, ok in rows:
    print("%-46s %5.1f%%  %s" % (name, v, "PASS" if ok(v) else "FAIL"))

# ---- part 2
print("\ninterviews (verdict [per project] / levels ownership,understanding,design):")
for cid in sorted({q["candidate"] for q in qs}):
    written = {norm(q["question"]): q for q in qs if q["candidate"] == cid}
    line = []
    for st in STYLES:
        cp = Copilot()
        cp.start(**start_args(cid, mode="ai_only"))
        asked = set()
        for _turn in range(9):
            s = cp.suggest()
            text = s["question"]
            if text is None:
                break
            text = norm(text)
            if text not in written or text in asked:
                proj = next((b.project for b in cp.bank if norm(b.text) == text), None)
                rest = [q for t, q in written.items() if t not in asked]
                pick = next((q for q in rest if q["project"] == proj), rest[0] if rest else None)
                if pick is None:
                    break
                text = norm(pick["question"])
            asked.add(text)
            cp.asked(written[text]["question"])
            cp.record(ans[written[text]["id"]][st])
        r = cp.report()
        line.append(
            "%s:%s[%s]/%s"
            % (
                st.split("_")[-1][:5],
                r["verdict"][:6],
                "".join(p["verdict"][0] for p in r["projects"]),
                "".join(
                    str(r["skills"][a]["level"] or "-") for a in ("ownership", "understanding", "design_reasoning")
                ),
            )
        )
    print(cid[-2:], "  ".join(line))
