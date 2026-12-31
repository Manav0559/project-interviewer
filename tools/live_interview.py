"""One AI-only interview from the command line, one call per turn. The interview is kept on disk between the calls.

  python3 tools/live_interview.py start candidate_01 SESSION      prints the first question
  python3 tools/live_interview.py answer SESSION "the answer"     records it, prints the next question or END

SESSION is any name. SESSION.pkl and, at the end, SESSION_report.json are written to LIVE_DIR (default
/tmp/live_interview). The live checks in doc/eval/RESULTS.md were run with this script.
"""

import json
import os
import pickle
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT + "/tests", ROOT]
os.chdir(ROOT)  # a relative LIVE_DIR is read from the repository root
from load import start_args
from interviewer.copilot import Copilot

MAX_TURNS = 10
LIVE_DIR = os.environ.get("LIVE_DIR", "/tmp/live_interview")


def session_file(session, suffix):
    return os.path.join(LIVE_DIR, session + suffix)


def save(session, cp):
    with open(session_file(session, ".pkl"), "wb") as f:
        pickle.dump(cp, f)


def load(session):
    with open(session_file(session, ".pkl"), "rb") as f:
        return pickle.load(f)


def ask_next(session, cp):
    q = cp.suggest()
    if q.get("question") and len(cp.turns) < MAX_TURNS:
        cp.asked(q["question"])
        print("QUESTION %d: %s" % (len(cp.turns), q["question"]))
    else:
        with open(session_file(session, "_report.json"), "w") as f:
            json.dump(cp.report(), f, indent=1)
        print("END. The interview is over. Thank you.")
    save(session, cp)


def main():
    if len(sys.argv) < {"start": 4, "answer": 3}.get(sys.argv[1] if len(sys.argv) > 1 else "", 99):
        sys.exit(__doc__)
    os.makedirs(LIVE_DIR, exist_ok=True)
    if sys.argv[1] == "start":
        candidate, session = sys.argv[2:4]
        cp = Copilot()
        cp.start(**start_args(candidate, mode="ai_only"))
    else:
        session = sys.argv[2]
        cp = load(session)
        cp.record(" ".join(sys.argv[3:]))
    ask_next(session, cp)


if __name__ == "__main__":
    main()
