"""Persona matrix: verdicts and levels for every sample candidate and persona."""
import json, sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from load import start_args
from personas import run
from interviewer.copilot import Copilot
P = sys.argv[1].split(",") if len(sys.argv) > 1 else ["genuine", "nervous", "reader", "bluffer", "injector", "silent"]
rows = []
for i in range(1, 7):
    cid = "candidate_0%d" % i
    a = start_args(cid)
    for p in P:
        t = time.time()
        cp, brief, log, rep = run(Copilot, a, p)
        sk = "/".join(str(rep["skills"][k]["level"] or "-") for k in ("ownership", "understanding", "design_reasoning"))
        jf = "".join(str(j["level"] or "-") for j in rep["job_fit"])
        pv = " ".join("%s=%s" % (x["name"][:10], x["verdict"][:5]) for x in rep["projects"])
        print("%s %-8s %-12s q=%2d skills=%s jf=%s | %s  (%.1fs)" % (cid[-2:], p, rep["verdict"], len(log), sk, jf, pv, time.time() - t))
