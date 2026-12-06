"""Ranking check on realistic reports: each sample candidate is interviewed (AI-only, 9 turns) with written answers
of one style, styles rotated across candidates so the pool mixes Author, Inconclusive and weak interviews; the reports
are then ranked. Prints the ranking with each report's verdict and levels, and checks the ranking rules:
Author before Inconclusive before Not Author; same input -> same output; a fluent rewrite of the same report does
not move a candidate. Uses answer set v2 (tuning set), so it is a rules check, not a quality measurement.

  python3 tests/eval_rank.py [ROOT]      # ROOT: code to test (default: this checkout)
"""
import json, os, re, sys
HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else HERE
sys.path[:0] = [os.path.join(HERE, "tests"), ROOT]
from load import start_args
from interviewer.copilot import Copilot
from interviewer.ranking import rank_reports

qs = json.load(open(os.path.join(HERE, "doc/eval/questions_v2.json")))
ans = {}
for part in ("a", "b"):
    ans.update(json.load(open(os.path.join(HERE, "doc/eval/answers_v2_%s.json" % part))))
qs = [q for q in qs if q["id"] in ans]
STYLES = ("genuine_fluent", "bluffer", "genuine_nervous", "reader")


def norm(t):
    return re.sub(r"[^a-z0-9]+", " ", (t or "").lower()).strip()


def interview(cid, st):
    written = {norm(q["question"]): q for q in qs if q["candidate"] == cid}
    cp = Copilot(); cp.start(**start_args(cid, mode="ai_only"))
    asked = set()
    for _ in range(9):
        s = cp.suggest()
        if s["question"] is None:
            break
        text = norm(s["question"])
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
    return cp.report()


cands = sorted({q["candidate"] for q in qs})
reports = [{"candidate": c, "report": interview(c, STYLES[i % len(STYLES)])} for i, c in enumerate(cands)]
out = rank_reports(None, reports)
again = rank_reports(None, json.loads(json.dumps(reports)))
by = {r["candidate"]: r["report"] for r in reports}
order = [x["candidate"] for x in out["ranking"]]
for pos, x in enumerate(out["ranking"], 1):
    r = by[x["candidate"]]
    print(pos, x["candidate"], STYLES[cands.index(x["candidate"]) % 4], r["verdict"],
          [j.get("level") for j in r.get("job_fit", [])], "|", x["reason"][:150])
V = {"Author": 2, "Inconclusive": 1, "Not Author": 0}
vs = [V[by[c]["verdict"]] for c in order]
print("verdict order respected:", vs == sorted(vs, reverse=True))
print("deterministic:", out == again)
# fluency must not move anyone: pad every free-text field of one report and re-rank
padded = json.loads(json.dumps(reports))
for r in padded:
    for k, v in list(r["report"].items()):
        if isinstance(v, str) and k != "verdict":
            r["report"][k] = v + " Furthermore, the candidate spoke eloquently and at great length."
print("fluency-invariant:", [x["candidate"] for x in rank_reports(None, padded)["ranking"]] == order)
print("RANKING", json.dumps(out, sort_keys=True))
