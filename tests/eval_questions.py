"""Answers to the reworded questions (doc/eval/questions_new23.json, answers_new23_*.json); rule in doc/eval/RESULTS.md.

Judge ratings per style, then AI-only interviews that use these answers for the reworded questions and the v16
answers for the others. Run once: python3 tests/eval_questions.py"""
import glob, json, os, re, sys
from collections import Counter, defaultdict
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
sys.path[:0] = [os.path.join(ROOT, "tests"), ROOT]
from load import start_args
from interviewer.copilot import Copilot
from interviewer import judge as J

STYLES = ("genuine_fluent", "genuine_nervous", "reader", "bluffer")
norm = lambda t: re.sub(r"[^a-z0-9]+", " ", (t or "").lower()).strip()
new = json.load(open("doc/eval/questions_new23.json"))
sets = [json.load(open(f)) for f in sorted(glob.glob("doc/eval/answers_new23_*.json"))]
old_q, old_a = json.load(open("doc/eval/questions_v2.json")), {}
for f in glob.glob("doc/eval/answers_v16_[ab].json"):
    old_a.update(json.load(open(f)))
rate, disowned, verdicts = defaultdict(Counter), 0, defaultdict(Counter)
for cid in sorted({n["candidate"] for n in new}):
    cp = Copilot(); cp.start(**start_args(cid, mode="ai_only"))
    bank = {norm(b.text): b for b in cp.bank}
    mine = {norm(n["question"]): n["id"] for n in new if n["candidate"] == cid}
    for text, qid in mine.items():
        q = bank[text]
        for s in sets:
            for st in STYLES:
                for a in s[qid][st]:
                    j = J.judge(q, a, cp.vocab.get(q.repo, set()), cp.absent.get(q.repo, {}), cp.public)
                    rate[st][j.quality] += 1
                    disowned += st.startswith("genuine") and j.quality == "dodge"
    written = {norm(q["question"]): q["id"] for q in old_q if q["candidate"] == cid and q["id"] in old_a}
    for s in sets:
        for k in (0, 1):
            for st in STYLES:
                cp = Copilot(); cp.start(**start_args(cid, mode="ai_only"))
                used = set()
                for _ in range(10):
                    text = cp.suggest()["question"]
                    if text is None:
                        break
                    n = norm(text)
                    if n in mine:
                        ans = s[mine[n]][st][k]
                    else:
                        if n not in written or n in used:
                            n = next((w for w in written if w not in used), None)
                            if n is None:
                                break
                            text = next(q["question"] for q in old_q if q["candidate"] == cid and norm(q["question"]) == n)
                        used.add(n)
                        ans = old_a[written[n]][st]
                    cp.asked(text); cp.record(ans)
                verdicts[st][cp.report()["verdict"]] += 1
share = lambda c: (c["strong"] + c["partial"], sum(c.values()))
for st in STYLES:
    print("%-16s %s  interviews %s" % (st, dict(rate[st]), dict(verdicts[st])))
g, n = map(sum, zip(share(rate["genuine_fluent"]), share(rate["genuine_nervous"])))
b, bn = share(rate["bluffer"])
na = verdicts["genuine_fluent"]["Not Author"] + verdicts["genuine_nervous"]["Not Author"]
print("1 genuine specific %d of %d (%.0f%%): %s" % (g, n, 100.0 * g / n, "PASS" if g >= 0.35 * n else "FAIL"))
print("2 bluffer specific %d of %d: %s" % (b, bn, "PASS" if b <= 2 else "FAIL"))
print("3 disowned %d, genuine Not Author %d: %s" % (disowned, na, "PASS" if not disowned and not na else "FAIL"))
