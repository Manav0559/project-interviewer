"""Match a job requirement to a repository: what code or history shows it."""

import os
import re

from .analysis import COMMENT_LINE, TECH, _hit_rank
from .repo import LANG

# (words of a requirement, how a repository shows it): "tests", "history" and "fixes" are handled in match(),
# "file:", "path:" and "ext:" look at file names, anything else is a pattern searched in the source code
SIGNALS = [
    (r"\btest", "tests"),
    (r"\b(git(?!hub|lab)|version control|commit)", "history"),
    (
        r"\b(github actions|gitlab ci|ci\b|ci/cd|continuous integration|release automation|goreleaser|jenkins)",
        r"path:(^|/)(\.github/workflows/|\.gitlab-ci|\.goreleaser|jenkinsfile|\.circleci/)",
    ),
    (
        r"\b(rest|http|api|endpoint|web service)",
        r"\b(GET|POST|PUT|DELETE|route|endpoint|http|status_code|HTTPServer|express|app\.(get|post))\b",
    ),
    (
        r"\b(sql|database|postgres|mysql|sqlite|relational)",
        r"(?i)\b(select\s|insert into|create table|sqlite3?|psycopg|jdbc|sequelize|knex)",
    ),
    (r"\b(docker|container)", "file:Dockerfile"),
    (r"\b(redis|cache|caching)", r"(?i)\b(redis|cache|lru)"),
    (r"\b(debug)", "fixes"),
    (r"\b(data structure|algorithm)", r"(?i)\b(hash|heap|tree|queue|stack|linked|graph|sort)"),
    (
        r"\b(storage|storing data|file format|persist)",
        r"(?i)\b(open\(|fopen|ofstream|write|json\.dump|fsync|sqlite|wal|serialize)",
    ),
    (
        r"\b(linux|unix|shell|command[- ]line|cli)\b",
        r"(?i)(argparse|argv|#!/|getopt|process\.argv|Makefile|spf13/cobra|"
        r"urfave/cli|\bclap::|use clap|\bclick\b|commander|yargs|picocli|flag\.(String|Int|Bool|Parse))",
    ),
    (r"\b(concurren|thread|parallel|async)", r"(?i)\b(thread|lock|mutex|synchronized|async|await|concurrent)"),
    (r"\b(front ?end|html|css|dom|browser|ui)", "ext:.html,.css,.jsx,.tsx,.vue"),
    (r"\b(etl|pipeline|data quality|schedul|cron)", r"(?i)\b(etl|pipeline|cron|schedule|validate|clean)"),
    (r"\b(object[- ]oriented|oop|class)", r"\bclass\s+[A-Z]\w*"),
]
# word in a requirement (as a pattern) -> language name used in repo.LANG
LANGS = {
    "python": "Python",
    "java": "Java",
    "javascript": "JavaScript",
    "node": "JavaScript",
    "typescript": "TypeScript",
    "c++": "C++",
    "c\\+\\+": "C++",
    "golang": "Go",
    "go": "Go",
    "rust": "Rust",
    "kotlin": "Kotlin",
    "ruby": "Ruby",
    "php": "PHP",
    "c#": "C#",
    "html": "HTML",
    "css": "CSS",
    "sql": "SQL",
}


def languages(label):
    """Programming languages a requirement label names (the label is the part before a colon)."""
    out = []
    for word, lang in sorted(LANGS.items()):
        if re.search(r"(?<![a-z+#])" + word + r"(?![a-z+#])", label.lower()) and lang not in out:
            out.append(lang)
    return out


def _names(low, term):
    """True when the lower-case text names the term as a word of its own."""
    return re.search(r"(?<![a-z])" + re.escape(term) + r"(?![a-z])", low) is not None


def match(req, pa, src):
    """List of evidence objects from one project that relate to the requirement (may be empty).

    The requirement's label decides what counts: incidental words of its text, such as "tested" in
    "Python: clear, tested scripts", do not. Only when the label is just a category is the text used.
    A requirement that names a language accepts only code in that language, except that SQL may also be
    embedded in code of another language.
    """
    f = pa.facts
    if f is None:
        return []
    repo = f.name
    low = req.label.lower()
    if not (languages(low) or any(_names(low, t) for t in TECH) or any(re.search(t, low) for t, _h in SIGNALS)):
        low = req.text.lower()  # "Backend: REST APIs": the label is only a category, the text says what is needed
    langs = languages(req.label)
    ev = []
    for lang in langs:
        files = [p for p in f.source_files() if _is_lang(p, lang)]
        if files:
            ev.append(src.code(repo, files[0], 1, min(10, len(f.repo.file_lines(files[0]) or [1]))))
    # technologies named in the requirement: a declared dependency or the code itself
    for term, rx in sorted(TECH.items()):
        if not _names(low, term) or any(re.search(t, term) for t, _h in SIGNALS):
            continue  # Docker, SQL databases, Redis ... have their own, stricter signal below
        dep = sorted(d for d in f.deps if re.search(rx, d, re.I))
        if dep:
            path = f.deps[dep[0]]
            lines = f.repo.file_lines(path) or []
            line = next((i for i, l in enumerate(lines, 1) if dep[0] in l.lower()), 1)
            ev.append(src.code(repo, path, line))
        else:
            hits = [h for h in f.grep(rx, paths=f.source_files(), limit=20) if not COMMENT_LINE.match(h[2] or "")]
            if hits:
                ev.append(src.code(repo, hits[0][0], hits[0][1]))
    for trig, how in SIGNALS:
        if not re.search(trig, low):
            continue
        if how == "tests":
            if f.tests:
                t = f.tests[0]
                ev.append(src.code(repo, t[0], t[1]))
            elif pa.build and pa.build.get("run_command") and "test" in (pa.build.get("run_command") or ""):
                ev.append(src.build_line(repo, r"(?i)pass|ok|ran \d+") or src.build(repo))
        elif how == "history":
            mine = getattr(pa, "mine_commits", [])
            if len(mine) >= 3:
                ev.append(src.commit(repo, mine[len(mine) // 2].sha))
        elif how == "fixes":
            for c in getattr(pa, "mine_commits", []):
                if re.search(r"(?i)\bfix|bug", c.subject):
                    ev.append(src.commit(repo, c.sha))
                    break
        elif how.startswith("file:"):
            name = how[5:].lower()
            for p in f.files:
                if p.split("/")[-1].lower() == name:
                    ev.append(src.code(repo, p, 1, min(10, len(f.repo.file_lines(p) or [1]))))
                    break
        elif how.startswith("path:"):
            rx = re.compile(how[5:], re.I)
            for p in f.files:
                if rx.search(p):
                    ev.append(src.code(repo, p, 1, min(10, len(f.repo.file_lines(p) or [1]))))
                    break
        elif how.startswith("ext:"):
            exts = tuple(how[4:].split(","))
            for p in f.files:
                if p.lower().endswith(exts):
                    ev.append(src.code(repo, p, 1, min(10, len(f.repo.file_lines(p) or [1]))))
                    break
        else:
            hits = f.grep(how, paths=f.source_files(), flags=0, limit=20)
            if hits:
                # code in the project's own folders first: not comments, scripts under dot-folders, demos
                h = min(hits, key=lambda h: (h[0].startswith(".") or "/." in h[0],) + _hit_rank(h))
                ev.append(src.code(repo, h[0], h[1]))
    ev = [e for e in ev if e and src.ok(e)]
    if langs:
        ev = [e for e in ev if e["type"] != "code" or "SQL" in langs or any(_is_lang(e["path"], l) for l in langs)]
    return ev


def _lang_of(path):
    return LANG.get(os.path.splitext(path)[1].lower(), "")


def _is_lang(path, lang):
    """True when the file is in that language ("C/C++" headers count for both)."""
    return lang in _lang_of(path).split("/")


def main_language_matches(pa, requirements):
    """True when the project's main language is one the job names."""
    f = pa.facts
    if f is None or not f.lang:
        return False
    named = {l for r in requirements for l in languages(r.label)}
    return f.lang[0][0] in named


def relevance(pa, requirements, src):
    """(score, evidence per requirement index) of a project for the job: a must-have match counts double, a
    successful build adds half a point."""
    score, per = 0.0, {}
    for i, req in enumerate(requirements):
        ev = match(req, pa, src)
        per[i] = ev
        if ev:
            score += 2.0 if req.must else 1.0
    if pa.build and pa.build.get("status") == "success":
        score += 0.5
    return score, per
