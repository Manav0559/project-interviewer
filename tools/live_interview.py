"""Turn-by-turn AI-only interview driver (state pickled between calls).
  live.py start <candidate_0N> <session>      -> prints first question
  live.py answer <session> <answer text...>   -> records the answer, prints next question or END + verdict
"""
import os, pickle, sys, json
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT + "/tests", ROOT]
os.chdir(ROOT)
from load import start_args
from interviewer.copilot import Copilot
D = os.environ.get("LIVE_DIR", "/tmp/live_interview"); os.makedirs(D, exist_ok=True)
def save(s, cp): pickle.dump(cp, open(os.path.join(D, s + ".pkl"), "wb"))
def load(s): return pickle.load(open(os.path.join(D, s + ".pkl"), "rb"))
def nxt(s, cp):
    q = cp.suggest()
    if not q.get("question") or len(cp.turns) >= 10:
        r = cp.report(); json.dump(r, open(os.path.join(D, s + "_report.json"), "w"), indent=1)
        print("END. The interview is over. Thank you."); save(s, cp); return
    cp.asked(q["question"]); save(s, cp)
    print("QUESTION %d: %s" % (len(cp.turns), q["question"]))
if sys.argv[1] == "start":
    cp = Copilot(); cp.start(**start_args(sys.argv[2], mode="ai_only")); nxt(sys.argv[3], cp)
else:
    s = sys.argv[2]; cp = load(s); cp.record(" ".join(sys.argv[3:])); nxt(s, cp)
