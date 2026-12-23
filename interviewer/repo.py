"""Facts about one repository, read from git: commits, authors, files, tests, dependencies."""

import json
import os
import re

from .util import git

# file extension -> language
LANG = {
    ".py": "Python",
    ".js": "JavaScript",
    ".mjs": "JavaScript",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".jsx": "JavaScript",
    ".java": "Java",
    ".kt": "Kotlin",
    ".c": "C",
    ".h": "C/C++",
    ".cpp": "C++",
    ".cc": "C++",
    ".hpp": "C++",
    ".go": "Go",
    ".rs": "Rust",
    ".rb": "Ruby",
    ".php": "PHP",
    ".cs": "C#",
    ".swift": "Swift",
    ".scala": "Scala",
    ".sql": "SQL",
    ".html": "HTML",
    ".css": "CSS",
    ".sh": "Shell",
    ".dart": "Dart",
    ".r": "R",
    ".m": "Objective-C",
    ".lua": "Lua",
    ".ipynb": "Python",
    ".vue": "JavaScript",
    ".svelte": "JavaScript",
    ".cxx": "C++",
    ".hh": "C++",
    ".kts": "Kotlin",
    ".ex": "Elixir",
    ".exs": "Elixir",
    ".hs": "Haskell",
    ".jl": "Julia",
}
# "build", "vendor" and the like are also feature names: below src/ or a folder of pages or components they are the
# candidate's own code ("src/build/planner.py", "src/pages/vendor/Dashboard.jsx")
_FEATURE = "".join(
    r"(?<!%s/)" % d
    for d in (
        "src",
        "pages",
        "components",
        "views",
        "routes",
        "screens",
        "features",
        "modules",
        "controllers",
        "services",
    )
)
# third-party or generated code committed into a repository is not the candidate's work
VENDORED = re.compile(
    r"(^|/)(node_modules|vendored|third_party|thirdparty|\.venv|venv|site-packages|__pycache__|\.next|\.nuxt|"
    r"Pods|\.gradle)/|(^|/)" + _FEATURE + r"(vendor|dist|build|target|obj|coverage)/|\.min\.(js|css)$|"
    r"(^|/)(package-lock\.json|yarn\.lock)$",
    re.I,
)
TEST_PATH = re.compile(
    r"(^|/)(tests?|__tests__|spec|specs)/|(^|/)test_[^/]*$|_test\.[a-z]+$|\.(test|spec)\.[a-z]+$", re.I
)
# JVM/.NET/Swift test classes are named FooTest / FooTests / FooSpec (case-sensitive: Contest.java is not a test)
TEST_CLASS = re.compile(r"(^|/)[A-Za-z0-9_]*(Test|Tests|Spec)\.(java|kt|cs|swift|scala)$")
CODE_EXT = set(LANG) - {".html", ".css", ".sql", ".sh"}
DOC_NAMES = ("readme", "license", "changelog", "contributing")
RUST_TEST = re.compile(r"^\s*#\[(tokio::)?test\]")
# a line that starts a test
TEST_PATTERNS = (
    re.compile(r"^\s*def (test\w*)\s*\("),  # python unittest/pytest
    re.compile(r"^\s*(?:it|test)\s*\(\s*['\"`]"),  # js
    re.compile(r"^\s*@Test\b"),  # junit
    re.compile(r"^\s*(?:TEST|TEST_F|TEST_CASE)\s*\("),  # gtest/catch
    re.compile(r"^\s*func (Test\w+)\s*\("),  # go
    RUST_TEST,
    re.compile(r"^\s*\[(Test|Fact|Theory|TestMethod)\b"),  # c# nunit/xunit/mstest
)


class Commit(object):
    """One commit: author, dates (author and committer), added and removed lines, files as (path, added, removed)."""

    __slots__ = ("sha", "name", "email", "adate", "cdate", "subject", "ins", "dels", "files", "parents", "coauthors")


class RepoFacts(object):
    """Everything read once from one repository's main branch, plus the queries the other modules run on it."""

    def __init__(self, repo):
        self.repo = repo
        self.name = repo.name
        self.commits = self._commits()  # oldest first
        self.files = self._files()  # sorted list of paths on main
        repo.preload()
        self.lang = self._languages()
        self.tests = self._tests()  # list of (path, line, text)
        self.deps = self._deps()

    # ----- git ----------------------------------------------------------
    def _commits(self):
        """All commits on main, oldest first, from one git log call (fields split by \\x1f, commits by \\x1e)."""
        sep = "\x1e"
        out = git(
            self.repo.path,
            "log",
            "main",
            "--reverse",
            "--no-renames",
            "--numstat",
            "--format="
            + sep
            + "%H%x1f%an%x1f%ae%x1f%at%x1f%ct%x1f%P%x1f%(trailers:key=Co-authored-by,valueonly,separator=%x1d)%x1f%s",
        )
        commits = []
        for block in out.split(sep):
            if not block.strip():
                continue
            head, _nl, rest = block.partition("\n")
            parts = head.split("\x1f")
            if len(parts) < 8:
                continue
            c = Commit()
            c.sha, c.name, c.email = parts[0], parts[1], parts[2].lower()
            c.adate, c.cdate = int(parts[3]), int(parts[4])
            c.parents = len(parts[5].split())
            # pair programming: "Co-authored-by: Name <email>" trailers, as (name, email)
            c.coauthors = []
            for v in parts[6].split("\x1d"):
                m = re.match(r"\s*(.*?)\s*<([^>]+)>", v)
                if m:
                    c.coauthors.append((m.group(1), m.group(2).strip().lower()))
            c.subject = "\x1f".join(parts[7:])
            c.ins = c.dels = 0
            c.files = []
            for line in rest.split("\n"):
                cols = line.split("\t")
                if len(cols) == 3:
                    a = int(cols[0]) if cols[0].isdigit() else 0
                    d = int(cols[1]) if cols[1].isdigit() else 0
                    c.ins += a
                    c.dels += d
                    c.files.append((cols[2], a, d))
            commits.append(c)
        return commits

    def _files(self):
        out = git(self.repo.path, "ls-tree", "-r", "-z", "--name-only", "main")
        return sorted(p for p in out.split("\0") if p)

    def _languages(self):
        """(language, lines) of the repository's own files, largest first."""
        counts = {}
        for path in self.files:
            ext = os.path.splitext(path)[1].lower()
            if ext in LANG and not VENDORED.search(path):
                lines = self.repo.file_lines(path) or []
                counts[LANG[ext]] = counts.get(LANG[ext], 0) + len(lines)
        return sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))

    def _tests(self):
        """(path, line, text) of every test found in files that look like test files."""
        found = []
        for path in self.files:
            low = path.lower()
            ext = os.path.splitext(path)[1].lower()
            if ext == ".rs" and "test" not in low and not VENDORED.search(path):
                # Rust unit tests live next to the code they test, in the same source file
                for i, line in enumerate(self.repo.file_lines(path) or [], 1):
                    if RUST_TEST.match(line):
                        found.append((path, i, line.strip()))
                continue
            if "test" not in low and "spec" not in low:
                continue
            if ext not in CODE_EXT:
                continue
            for i, line in enumerate(self.repo.file_lines(path) or [], 1):
                for pat in TEST_PATTERNS:
                    if pat.search(line):
                        found.append((path, i, line.strip()))
                        break
        return found

    def _deps(self):
        """Declared dependencies: lower-case name -> manifest that declares it."""
        deps = {}
        for path in self.files:
            base = os.path.basename(path).lower()
            if base == "package.json":
                lines = self.repo.file_lines(path) or []
                try:
                    data = json.loads("\n".join(lines))
                    for key in ("dependencies", "devDependencies"):
                        for dep in sorted((data.get(key) or {})):
                            deps[dep.lower()] = path
                except ValueError:
                    pass
            elif base in ("requirements.txt", "requirements-dev.txt"):
                for line in self.repo.file_lines(path) or []:
                    m = re.match(r"\s*([A-Za-z0-9_.-]+)", line)
                    if m and not line.strip().startswith("#"):
                        deps[m.group(1).lower()] = path
            elif base == "pyproject.toml":
                text = "\n".join(self.repo.file_lines(path) or [])
                for block in re.findall(r"(?:^|\n)\s*(?:dependencies|requires)\s*=\s*\[(.*?)\]", text, re.S):
                    for name in re.findall(r"[\"']\s*([A-Za-z0-9_.-]+)", block):
                        if name.lower() not in ("setuptools", "wheel", "hatchling", "flit_core", "poetry-core"):
                            deps[name.lower()] = path
            elif base == "pom.xml":
                text = "\n".join(self.repo.file_lines(path) or [])
                for block in re.findall(r"<dependency>(.*?)</dependency>", text, re.S):
                    m = re.search(r"<artifactId>([^<]+)</artifactId>", block)
                    if m:
                        deps[m.group(1).lower()] = path
            elif base in ("build.gradle", "build.gradle.kts"):
                for line in self.repo.file_lines(path) or []:
                    m = re.search(r"(?:implementation|api|compile)\w*\s*\(?\s*['\"]([^:'\"]+):([^:'\"]+)", line)
                    if m:
                        deps[m.group(2).lower()] = path
            elif base == "go.mod":
                for line in self.repo.file_lines(path) or []:
                    m = re.match(r"\s*(?:require\s+)?([a-z0-9.-]+\.[a-z]+/\S+)\s+v", line)
                    if m:
                        deps[m.group(1).lower()] = path
            elif base == "cargo.toml":
                section = ""
                for line in self.repo.file_lines(path) or []:
                    if line.strip().startswith("["):
                        section = line.strip()
                    elif "dependencies" in section:
                        m = re.match(r"\s*([A-Za-z0-9_-]+)\s*=", line)
                        if m:
                            deps[m.group(1).lower()] = path
        return deps

    # ----- queries ------------------------------------------------------
    def code_files(self):
        """The repository's own code files: no documentation, no vendored or generated files."""
        return [
            p
            for p in self.files
            if os.path.splitext(p)[1].lower() in LANG
            and not os.path.basename(p).lower().startswith(DOC_NAMES)
            and not VENDORED.search(p)
        ]

    def source_files(self):
        """Code files that are not tests (by test-file conventions, not any path containing 'test')."""
        return [p for p in self.code_files() if not TEST_PATH.search(p) and not TEST_CLASS.search(p)]

    def readme(self):
        """Path of the README in the top folder, or None."""
        for path in self.files:
            if "/" not in path and os.path.basename(path).lower().startswith("readme"):
                return path
        return None

    def grep(self, pattern, paths=None, flags=re.I, limit=20):
        """(path, line_no, text) of the first matching lines on main, in the order of paths (default: all files)."""
        rx = re.compile(pattern, flags)
        out = []
        for path in (paths if paths is not None else self.files):
            lines = self.repo.file_lines(path)
            if not lines:
                continue
            for i, line in enumerate(lines, 1):
                if rx.search(line):
                    out.append((path, i, line))
                    if len(out) >= limit:
                        return out
        return out

    def total_ins(self):
        """Lines added over the whole history."""
        return sum(c.ins for c in self.commits)
