"""Shared helper: the arguments of start() for a sample candidate of the starter kit.

The kit is read from KIT_DIR or ./kit. The repositories are cloned once into _cands/ (ignored by git).
"""

import json
import os
import re
import subprocess

KIT = os.environ.get("KIT_DIR") or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "kit")
CANDS = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "_cands")


def start_args(cid, jd=None, mode="copilot"):
    d = os.path.join(KIT, "candidates", cid)
    cj = json.load(open(os.path.join(d, "candidate.json")))
    repos = []
    for r in cj["repos"]:
        path = os.path.join(CANDS, cid, r["name"])
        if not os.path.isdir(path):
            subprocess.run(["git", "clone", "-q", os.path.join(d, r["bundle"]), path], check=True)
        repos.append({"name": r["name"], "url": r["url"], "path": path})
    builds = []
    for b in cj["build_results"]:
        e = dict(b)
        e["build_log_path"] = os.path.join(d, e.pop("build_log"))
        ro = e.pop("run_output", None)
        e["run_output_path"] = os.path.join(d, ro) if ro else None
        builds.append(e)
    return dict(
        resume={"pdf_path": os.path.join(d, "resume.pdf"), "text_path": os.path.join(d, "resume.txt")},
        repos=repos,
        job_description={"path": jd or os.path.join(d, "job_description.md")},
        build_results=builds,
        mode=mode,
    )


def answer_set(name):
    """(questions, answers) of one written answer set, v2 ... v16."""
    here = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "doc", "eval")
    ans = {}
    for part in ("a", "b"):
        ans.update(json.load(open(os.path.join(here, "answers_%s_%s.json" % (name, part)))))
    return [q for q in json.load(open(os.path.join(here, "questions_v2.json"))) if q["id"] in ans], ans


def norm(t):
    """Question text without punctuation differences."""
    return re.sub(r"[^a-z0-9]+", " ", (t or "").lower()).strip()


def written_interview(cp, cid, style, qs, ans, suffix="", count=None):
    """Interview a started Copilot with written answers, as eval_set.py does: nine turns, and a suggestion without a
    written answer is replaced by the first unasked written question of the same project. Returns the report."""
    written = {norm(q["question"]): q for q in qs if q["candidate"] == cid}
    asked = set()
    for _ in range(9):
        text = norm(cp.suggest()["question"])
        if not text:
            break
        planned = next((b for b in cp.bank if norm(b.text) == text), None)
        if text not in written or text in asked:
            rest = [q for t, q in written.items() if t not in asked]
            pick = next((q for q in rest if planned and q["project"] == planned.project), rest[0] if rest else None)
            if pick is None:
                break
            if count is not None:
                count["replaced"] += 1
                count["follow_ups"] += planned is None
            text = norm(pick["question"])
        if count is not None:
            count["questions"] += 1
        asked.add(text)
        cp.asked(written[text]["question"])
        cp.record(ans[written[text]["id"]][style] + suffix)
    return cp.report()
