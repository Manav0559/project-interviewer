"""Honest sentences and real admissions against the pattern for disowning the work.

python3 tests/eval_sentences.py design show     the half used to write the patterns, with the misses
python3 tests/eval_sentences.py test            the half kept unread until it was measured: counts only
python3 tests/eval_sentences.py test2           the larger set (doc/eval/sentences2.json)
python3 tests/eval_sentences.py test3           the third set (doc/eval/sentences3.json)
"""

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from interviewer import judge as J  # noqa: E402

FILES = {"test2": "sentences2.json", "test3": "sentences3.json"}
half = sys.argv[1] if len(sys.argv) > 1 else "design"
path = os.path.join(ROOT, "doc/eval", FILES.get(half, "sentences.json"))
rows = [r for r in json.load(open(path)) if r["half"] == half]


def disowns(text):
    t, _removed = J.split_injection(text)
    return bool(J.DODGE.search(J.COURSE.sub(" ", t)))


for w in ("B", "A"):
    for kind in ("honest", "admission"):
        xs = [r["text"] for r in rows if r["writer"] == w and r["kind"] == kind]
        if not xs:
            continue
        hit = [x for x in xs if disowns(x)]
        print("model %s  %-10s counted as disowning: %d of %d" % (w, kind, len(hit), len(xs)))
        if "show" in sys.argv:
            for x in hit if kind == "honest" else [x for x in xs if x not in hit]:
                print("     ", "FALSE" if kind == "honest" else "missed", "|", x)
print("sentences cut as addressed to the system: %d" % sum(1 for r in rows if J.split_injection(r["text"])[1]))
