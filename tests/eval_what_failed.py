"""The follow-up "what did you try first that did not work?" against the present one (doc/eval/what_failed.json).

  python3 tests/eval_what_failed.py

The answers were written by AI models: the author from a private diary, the reader from study notes, both without the code.
"""

import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [ROOT + "/tests", ROOT]
from load import start_args
from interviewer.copilot import Copilot
from interviewer.questions import Question

rows = json.load(open(os.path.join(ROOT, "doc/eval/what_failed.json")))
ratings = {}
print("%-20s %-24s %s" % ("project", "old: author / reader", "new: author / reader"))
for r in rows:
    for form in ("old", "new"):
        for role in ("author", "reader"):
            cp = Copilot()
            cp.start(**start_args(r["candidate"]))
            b = next(q for q in cp.bank if q.id == r["bank_id"])
            # a real follow-up keeps the area, expected facts and evidence of the question it follows
            cp.current = Question(
                b.id + "f",
                b.area,
                r[form + "_follow_up"],
                b.reason,
                b.project,
                b.repo,
                b.evidence,
                b.expected,
                b.level,
                b.kind + "_f",
                0,
            )
            cp.asked(r[form + "_follow_up"])
            cp.record(r[role][form])
            ratings.setdefault((form, role), []).append(cp.turns[-1]["j"].quality)
    print(
        "%-20s %-24s %s"
        % (r["id"], *(" / ".join(ratings[form, role][-1] for role in ("author", "reader")) for form in ("old", "new")))
    )
for (form, role), xs in sorted(ratings.items(), reverse=True):
    print(
        "%s question, %-6s: credit %d of %d, strong %d"
        % (form, role, sum(x in ("strong", "partial") for x in xs), len(xs), xs.count("strong"))
    )
