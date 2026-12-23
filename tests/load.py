"""Shared helper: the arguments of start() for a sample candidate of the starter kit.

The kit is read from KIT_DIR or ./kit. The repositories are cloned once into _cands/ (ignored by git).
"""
import json, os, subprocess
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
    return dict(resume={"pdf_path": os.path.join(d, "resume.pdf"), "text_path": os.path.join(d, "resume.txt")},
                repos=repos, job_description={"path": jd or os.path.join(d, "job_description.md")},
                build_results=builds, mode=mode)
