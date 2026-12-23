"""The candidate's inputs, and the only place where evidence objects are made.

Every evidence object a reply contains is built here and checked against the
same rules the harness uses (quotes match after whitespace normalisation,
line ranges exist on main, commits are on main, repo names are real). An
object that would fail is dropped, never returned.
"""

import os
import re
import subprocess

from .util import git, normalize, read_text

_COMMIT = re.compile(r"[0-9a-f]{7,40}")


class Repo(object):
    """Read access to the files and commits on main of one repository, with everything read kept in memory."""

    MAX_BLOB = 1 << 20  # files above 1 MiB are not read (generated or data files)

    def __init__(self, name, url, path):
        self.name = name
        self.url = url
        self.path = path
        self._lines = {}  # path -> lines, or None for a file that is not readable text
        self._tree = None  # path -> (mode, blob sha, size)
        self._shas = None

    def shas(self):
        """Every commit id on main."""
        if self._shas is None:
            self._shas = git(self.path, "rev-list", "main", check=False).split()
        return self._shas

    def file_lines(self, rel):
        """Lines of a regular file on main, or None if it is not one (or too large to read)."""
        if self._tree is None:
            self._load_tree()
        if rel in self._lines:
            return self._lines[rel]
        entry = self._tree.get(rel)
        if entry is None or entry[0] not in ("100644", "100755"):
            self._lines[rel] = None
            return None
        self._load_blobs([rel])
        return self._lines.get(rel)

    def _load_tree(self):
        self._tree = {}
        out = git(self.path, "ls-tree", "-r", "-z", "-l", "main", check=False)
        for entry in out.split("\0"):
            if not entry:
                continue
            meta, _tab, name = entry.partition("\t")
            parts = meta.split()
            if len(parts) >= 4:
                size = int(parts[3]) if parts[3].isdigit() else 0
                self._tree[name] = (parts[0], parts[2], size)

    def preload(self):
        """Read every regular text file on main with one git process."""
        if self._tree is None:
            self._load_tree()
        self._load_blobs(sorted(self._tree))

    def _load_blobs(self, paths):
        """Read files with one "git cat-file --batch" process. Its output is, for each file, a header line
        "<sha> blob <size>" followed by that many bytes and a newline."""
        want = [
            (p, self._tree[p][1])
            for p in paths
            if p not in self._lines and p in self._tree and self._tree[p][0] in ("100644", "100755")
        ]
        small = [(p, sha) for p, sha in want if self._tree[p][2] <= self.MAX_BLOB]
        for p, _sha in want:
            if self._tree[p][2] > self.MAX_BLOB:
                self._lines[p] = None
        if not small:
            return
        done = subprocess.run(
            ["git", "-c", "safe.directory=*", "-C", self.path, "cat-file", "--batch"],
            input="".join(sha + "\n" for _p, sha in small).encode(),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
        data, pos = done.stdout, 0
        for k, (p, sha) in enumerate(small):
            nl = data.find(b"\n", pos)
            header = data[pos:nl].split() if nl >= 0 else []
            if nl < 0:  # truncated output: everything left is unreadable
                for p2, _s in small[k:]:
                    self._lines[p2] = None
                return
            pos = nl + 1
            if (
                len(header) != 3
                or header[1] != b"blob"
                or not header[2].isdigit()
                or header[0].decode("ascii", "replace") != sha
            ):
                self._lines[p] = None  # "<sha> missing" or anything unexpected: one header line, no body
                continue
            size = int(header[2])
            blob = data[nl + 1 : nl + 1 + size]
            if len(blob) < size:  # truncated body
                for p2, _s in small[k:]:
                    self._lines[p2] = None
                return
            pos = nl + 1 + size + 1
            if b"\0" in blob[:8000]:
                self._lines[p] = None  # binary
                continue
            lines = blob.decode("utf-8", "replace").split("\n")
            if lines and lines[-1] == "":
                lines.pop()
            self._lines[p] = lines


class Sources(object):
    """The resume, job description, repositories, build output and answers of one interview."""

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
        self.answers = {}  # turn number -> answer text

    # ----- checks -------------------------------------------------------
    def ok(self, ev, allow_answer=True):
        """True when the harness would accept this evidence object."""
        kind = ev.get("type")
        if kind == "code":
            repo = self.repos.get(ev.get("repo"))
            if repo is None:
                return False
            lines = repo.file_lines(ev.get("path", ""))
            s, e = ev.get("start_line"), ev.get("end_line")
            return lines is not None and isinstance(s, int) and isinstance(e, int) and 1 <= s <= e <= len(lines)
        if kind == "commit":
            repo = self.repos.get(ev.get("repo"))
            sha = ev.get("commit", "")
            return (
                repo is not None
                and bool(_COMMIT.fullmatch(sha))
                and sum(1 for full in repo.shas() if full.startswith(sha)) == 1
            )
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
        """Code evidence with the line range cut to the file, or None when the file cannot be read."""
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
        """Build evidence quoting the first matching line of the run output, else of the build log; None without one."""
        for key in ("run_output_path", "build_log_path"):
            text = self.build_texts.get(repo, {}).get(key, "")
            for line in text.split("\n"):
                if re.search(pattern, line) and line.strip():
                    return self.build(repo, line.strip())
        return None
