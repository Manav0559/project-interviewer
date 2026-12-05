"""The candidate's inputs, and the only place where evidence objects are made.

Every evidence object a reply contains is built here and checked against the
same rules the harness uses (quotes match after whitespace normalisation,
line ranges exist on main, commits are on main, repo names are real). An
object that would fail is dropped, never returned.
"""

import os
import re

from .util import git, normalize, read_text

_COMMIT = re.compile(r"[0-9a-f]{7,40}")


class Repo(object):
    def __init__(self, name, url, path):
        self.name = name
        self.url = url
        self.path = path
        self._lines = {}
        self._shas = None

    def shas(self):
        if self._shas is None:
            self._shas = git(self.path, "rev-list", "main", check=False).split()
        return self._shas

    def file_lines(self, rel):
        """Lines of a file on main (list of str), or None if it is not a regular file there."""
        if rel not in self._lines:
            self._lines[rel] = self._read_main(rel)
        return self._lines[rel]

    def _read_main(self, rel):
        listed = git(self.path, "ls-tree", "-z", "main", "--", rel, check=False)
        entries = [e for e in listed.split("\0") if e]
        mode = None
        for entry in entries:
            meta, _tab, name = entry.partition("\t")
            if name == rel:
                mode = meta.split(" ")[0]
        if mode not in ("100644", "100755"):
            return None
        blob = git(self.path, "cat-file", "blob", "main:" + rel, check=False)
        lines = blob.split("\n")
        if lines and lines[-1] == "":
            lines.pop()
        return lines


class Sources(object):
    def __init__(self, resume, repos, job_description, build_results):
        self.resume_path = resume.get("text_path")
        self.resume_text = read_text(self.resume_path) if self.resume_path else ""
        self.resume_norm = normalize(self.resume_text)
        self.jd_text = read_text(job_description["path"])
        self.jd_norm = normalize(self.jd_text)
        self.repos = {}
        for item in repos:
            self.repos[item["name"]] = Repo(item["name"], item.get("url") or "", item["path"])
        self.repo_order = [item["name"] for item in repos]
        self.builds = {}
        self.build_texts = {}
        for item in build_results:
            self.builds[item["repo"]] = item
            texts = {}
            for key in ("build_log_path", "run_output_path"):
                path = item.get(key)
                if path and os.path.exists(path):
                    texts[key] = read_text(path)
            self.build_texts[item["repo"]] = texts
        self.answers = {}

    # ----- checks -------------------------------------------------------
    def ok(self, ev, allow_answer=True):
        kind = ev.get("type")
        if kind == "code":
            repo = self.repos.get(ev.get("repo"))
            if repo is None:
                return False
            lines = repo.file_lines(ev.get("path", ""))
            s, e = ev.get("start_line"), ev.get("end_line")
            return (lines is not None and isinstance(s, int) and isinstance(e, int)
                    and 1 <= s <= e <= len(lines))
        if kind == "commit":
            repo = self.repos.get(ev.get("repo"))
            sha = ev.get("commit", "")
            return (repo is not None and bool(_COMMIT.fullmatch(sha))
                    and sum(1 for full in repo.shas() if full.startswith(sha)) == 1)
        if kind == "build":
            if ev.get("repo") not in self.repos:
                return False
            if "quote" not in ev:
                return True
            q = normalize(ev["quote"])
            return bool(q) and any(q in normalize(t) for t in self.build_texts.get(ev["repo"], {}).values())
        if kind == "resume":
            q = normalize(ev.get("quote", ""))
            return bool(q) and q in self.resume_norm
        if kind == "job_description":
            q = normalize(ev.get("quote", ""))
            return bool(q) and q in self.jd_norm
        if kind == "answer":
            if not allow_answer:
                return False
            a = self.answers.get(ev.get("turn"))
            q = normalize(ev.get("quote", ""))
            return bool(q) and a is not None and q in normalize(a)
        return False

    def clean(self, evidence, allow_answer=True):
        """Keep only valid evidence, without duplicates, in a stable order."""
        out, seen = [], set()
        for ev in evidence:
            if not isinstance(ev, dict) or not self.ok(ev, allow_answer):
                continue
            key = tuple(sorted((k, str(v)) for k, v in ev.items()))
            if key in seen:
                continue
            seen.add(key)
            out.append(ev)
        return out

    # ----- builders -----------------------------------------------------
    def code(self, repo, path, start, end=None):
        end = start if end is None else end
        lines = self.repos[repo].file_lines(path) if repo in self.repos else None
        if not lines:
            return None
        start = max(1, min(start, len(lines)))
        end = max(start, min(end, len(lines)))
        return {"type": "code", "repo": repo, "path": path, "start_line": start, "end_line": end}

    def commit(self, repo, sha):
        return {"type": "commit", "repo": repo, "commit": sha}

    def build(self, repo, quote=None):
        ev = {"type": "build", "repo": repo}
        if quote:
            ev["quote"] = quote
        return ev

    def resume(self, quote):
        return {"type": "resume", "quote": quote}

    def jd(self, quote):
        return {"type": "job_description", "quote": quote}

    def answer(self, turn, quote):
        return {"type": "answer", "turn": turn, "quote": quote}

    def build_line(self, repo, pattern):
        """A build evidence quoting the first build/run line that matches pattern."""
        for key in ("run_output_path", "build_log_path"):
            text = self.build_texts.get(repo, {}).get(key, "")
            for line in text.split("\n"):
                if re.search(pattern, line) and line.strip():
                    return self.build(repo, line.strip())
        return None
