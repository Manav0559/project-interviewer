"""The same genuine answers in four ways of speaking (doc/eval/answers_speech_*.json), next to the originals in v16.

  python3 tests/eval_speech.py

Rule and result: doc/eval/RESULTS.md, "How a genuine author speaks". Prints counts, then every answer that was read as
disowning the work. The last line is PASS when no interview ends Not Author.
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

STYLES = ("original", "second_language", "mixed", "transcribed", "terse")


def load(name):
    out = {}
    for part in "ab":
        out.update(json.load(open(os.path.join(ROOT, "doc/eval/answers_%s_%s.json" % (name, part)))))
    return out


def norm(t):
    return re.sub(r"[^a-z0-9]+", " ", (t or "").lower()).strip()


def start(cid):
    cp = Copilot()
    cp.start(**start_args(cid, mode="ai_only"))
    return cp


speech, original = load("speech"), load("v16")
answers = {q: dict(a, original=original[q]["genuine_fluent"]) for q, a in speech.items()}
questions = [q for q in json.load(open(os.path.join(ROOT, "doc/eval/questions_v2.json"))) if q["id"] in answers]
candidates = sorted({q["candidate"] for q in questions})

quality, disowning = defaultdict(Counter), []
for cid in candidates:
    cp = start(cid)
    bank = {norm(b.text): b for b in cp.bank}
    for q in (x for x in questions if x["candidate"] == cid):
        Q = bank.get(norm(q["question"])) or cp._bank_question(q["question"]) or cp._own_question(q["question"])
        vocab = cp.vocab.get(Q.repo, set()) if Q.repo else set().union(*cp.vocab.values())
        absent = cp.absent.get(Q.repo, {}) if Q.repo else {}
        for style in STYLES:
            j = J.judge(Q, answers[q["id"]][style], vocab, absent, cp.public)
            quality[style][j.quality] += 1
            if j.quality == "dodge":
                disowning.append((style, q["id"], answers[q["id"]][style]))
print("%d questions" % len(questions))
for style in STYLES:
    c = quality[style]
    print(
        "  %-16s specific or partly specific %5.1f%%  %s"
        % (style, 100.0 * (c["strong"] + c["partial"]) / len(questions), dict(c))
    )


def interview(cid, style, no_commits):
    cp = start(cid)
    if no_commits:  # treat every project as if no commit were linked to the candidate
        for pa in cp.ranked:
            pa.prior = "none"
    written = {norm(q["question"]): q for q in questions if q["candidate"] == cid}
    asked = set()
    for _turn in range(9):
        text = cp.suggest()["question"]
        if text is None:
            break
        text = norm(text)
        if text not in written or text in asked:
            project = next((b.project for b in cp.bank if norm(b.text) == text), None)
            rest = [q for t, q in written.items() if t not in asked]
            if not rest:
                break
            text = norm(next((q for q in rest if q["project"] == project), rest[0])["question"])
        asked.add(text)
        cp.asked(written[text]["question"])
        cp.record(answers[written[text]["id"]][style])
    report = cp.report()
    return report["verdict"], [p["verdict"] for p in report["projects"]]


failed = 0
for no_commits in (False, True):
    print("history %s:" % ("without commits by the candidate" if no_commits else "as it is"))
    for style in STYLES:
        runs = [interview(cid, style, no_commits) for cid in candidates]
        projects = Counter(v for _r, ps in runs for v in ps)
        failed += sum(r == "Not Author" or "Not Author" in ps for r, ps in runs)
        print("  %-16s reports %s  projects %s" % (style, dict(Counter(r for r, _ps in runs)), dict(projects)))
print("answers read as disowning: %d" % len(disowning))
for d in disowning:
    print("  ", *d)
print("PASS" if not failed else "FAIL: %d interviews with a Not Author" % failed)
