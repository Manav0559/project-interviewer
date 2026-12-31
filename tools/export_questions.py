"""Export every question of the current question bank, with the code an author would remember, so that independent
writers can answer it (this made doc/eval/questions_v2.json).

  python3 tools/export_questions.py OUT.json
"""

import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "tests"), ROOT]
from load import start_args
from interviewer.copilot import Copilot

if len(sys.argv) != 2:
    sys.exit(__doc__)


def context(cp, q):
    """The code or commits behind a question; the start of the README when it has none."""
    parts = []
    for e in [x for x in q.evidence if x][:3]:
        repo = cp.src.repos.get(e.get("repo"))
        if repo is None:
            continue
        if e.get("type") == "code":
            lines = repo.file_lines(e["path"]) or []
            a = max(1, e["start_line"] - 5)
            b = min(len(lines), (e.get("end_line") or e["start_line"]) + 35)
            parts.append("%s lines %d-%d:\n%s" % (e["path"], a, b, "\n".join(lines[a - 1 : b])))
        elif e.get("type") == "commit":
            show = subprocess.run(
                [
                    "git",
                    "-C",
                    repo.path,
                    "show",
                    "--stat",
                    "--patch",
                    "-U2",
                    "--format=commit message: %B",
                    e["commit"],
                ],
                capture_output=True,
                text=True,
            ).stdout
            parts.append(show[:3500])
    if q.repo and not parts:
        f = next((pa.facts for pa in cp.analyses if pa.facts is not None and pa.facts.name == q.repo), None)
        if f is not None and f.readme():
            parts.append("README:\n" + "\n".join(f.readme()[:40]))
    return "\n\n---\n".join(parts)[:7000]


out = []
for i in range(1, 7):
    cid = "candidate_0%d" % i
    cp = Copilot()
    cp.start(**start_args(cid, mode="ai_only"))
    seen = set()
    for q in cp.bank:
        if q.text in seen:
            continue
        seen.add(q.text)
        n = sum(1 for x in out if x["candidate"] == cid) + 1
        out.append(
            {
                "id": "%s/n%02d" % (cid, n),
                "candidate": cid,
                "project": q.project,
                "repo": q.repo,
                "kind": q.kind,
                "question": q.text,
                "context": context(cp, q),
            }
        )
json.dump(out, open(sys.argv[1], "w"), indent=1, ensure_ascii=False)
print(len(out), "questions")
