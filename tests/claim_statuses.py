"""Print the status of every resume claim of the sample candidates (needs the starter kit at ./kit or KIT_DIR).

  python3 tests/claim_statuses.py | diff tests/expected_claims.txt -

The diff is the check: no output means that nothing changed. The script itself always exits 0. A difference must be
intended: claim statuses are not verdict inputs, so the answer sets cannot catch a change in them.
"""

import os
import sys

sys.path[:0] = [os.path.dirname(os.path.dirname(os.path.abspath(__file__))), os.path.dirname(os.path.abspath(__file__))]
from load import start_args
from interviewer.copilot import Copilot

for n in range(1, 7):
    cid = "candidate_%02d" % n
    cp = Copilot()
    cp.start(**start_args(cid, mode="copilot"))
    for pa in cp.analyses:
        for i, c in enumerate(pa.claims, 1):
            print("%s | %s | claim %d | %s" % (cid, pa.project.name, i, c["status"]))
