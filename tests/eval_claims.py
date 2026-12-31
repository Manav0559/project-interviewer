"""Claim cases: each is a resume claim with a small repository that does or does not support it.

  python3 tests/eval_claims.py [OUT.json]                          technology claims (doc/eval/claim_cases.json)
  CASES=count_cases.json python3 tests/eval_claims.py [OUT.json]   numbers of tests
  CASES=context_cases.json python3 tests/eval_claims.py [OUT.json] technology named only in passing

Builds every repository, prints how many supported and unsupported claims got each status, and writes the status of
every case to OUT.json. CODE_DIR=<folder> measures the interviewer code of another checkout.
"""

import json
import os
import subprocess
import sys
import tempfile
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.environ.get("CODE_DIR") or ROOT)
from interviewer.copilot import Copilot

ENV = dict(
    os.environ,
    GIT_CONFIG_GLOBAL="/dev/null",
    GIT_AUTHOR_NAME="Asha Rao",
    GIT_AUTHOR_EMAIL="asha.rao@example.com",
    GIT_COMMITTER_NAME="Asha Rao",
    GIT_COMMITTER_EMAIL="asha.rao@example.com",
)


def status(case, d):
    repo = os.path.join(d, "proj")
    os.makedirs(repo)
    git = lambda *a: subprocess.run(["git", *a], cwd=repo, env=ENV, check=True, capture_output=True)
    git("init", "-q", "-b", "main")
    for path, text in case["files"].items():
        p = os.path.normpath(os.path.join(repo, path))
        assert p.startswith(repo + os.sep), path
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "w").write(text if isinstance(text, str) else json.dumps(text))
    git("add", "-A", "-f")
    git("commit", "-q", "-m", "Add project files")
    w = lambda n, t: (open(os.path.join(d, n), "w").write(t), os.path.join(d, n))[1]
    claim = " ".join(case["claim"].split())
    resume = w(
        "r.txt",
        "Asha Rao\nasha.rao@example.com\n\nPROJECTS\nproj | Jan 2025 - Jun 2025\nhttps://github.com/asharao/proj\n- %s\n\nEDUCATION\nB.Tech\n"
        % claim,
    )
    cp = Copilot()
    cp.start(
        resume={"pdf_path": resume, "text_path": resume},
        repos=[{"name": "proj", "url": "https://github.com/asharao/proj", "path": repo}],
        job_description={"path": w("jd.md", "# Intern\n\n## Must have\n- Python\n")},
        mode="copilot",
        build_results=[]
        if not case.get("run_output")
        else [
            {
                "repo": "proj",
                "status": "success",
                "environment": "Docker",
                "build_command": "make",
                "build_exit_code": 0,
                "build_log_path": w("b.log", "ok\n"),
                "run_command": "make test",
                "run_exit_code": 0,
                "run_output_path": w("run.txt", case["run_output"]),
            }
        ],
    )
    claims = [c for pa in cp.analyses for c in pa.claims]
    return claims[0]["status"] if claims else "not read as a claim"


cases = json.load(open(os.path.join(ROOT, "doc/eval", os.environ.get("CASES", "claim_cases.json"))))
out = []
for c in cases:
    with tempfile.TemporaryDirectory() as d:
        out.append(status(c, os.path.realpath(d)))
for want in (True, False):
    print(
        "supported" if want else "unsupported",
        dict(Counter(s for s, c in zip(out, cases) if bool(c["supported"]) is want)),
    )
if len(sys.argv) > 1:
    json.dump(out, open(sys.argv[1], "w"))
