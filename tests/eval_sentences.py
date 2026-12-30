"""Honest sentences and real admissions (doc/eval/sentences.json) against the pattern for disowning the work.

  python3 tests/eval_sentences.py design show     the half used to write the patterns, with the misses
  python3 tests/eval_sentences.py test            the half kept unread until it was measured: counts only
"""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from interviewer import judge as J

half = sys.argv[1] if len(sys.argv) > 1 else "design"
rows = [r for r in json.load(open(os.path.join(ROOT, "doc/eval/sentences.json"))) if r["half"] == half]


def disowns(text):
    t, _removed = J.split_injection(text)
    return bool(J.DODGE.search(J.COURSE.sub(" ", t)))


for w in ("B", "A"):
    for kind in ("honest", "admission"):
        xs = [r["text"] for r in rows if r["writer"] == w and r["kind"] == kind]
        hit = [x for x in xs if disowns(x)]
        print("model %s  %-10s counted as disowning: %d of %d" % (w, kind, len(hit), len(xs)))
        if "show" in sys.argv:
            for x in (hit if kind == "honest" else [x for x in xs if x not in hit]):
                print("     ", "FALSE" if kind == "honest" else "missed", "|", x)
print("sentences cut as addressed to the system: %d" % sum(1 for r in rows if J.split_injection(r["text"])[1]))
