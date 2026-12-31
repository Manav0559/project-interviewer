"""The question bank, built in start() from the code, the history and the flags.

Each question carries the facts a knowledgeable answer is expected to touch
(taken from the code or the commit diff), the area and the target level of
the skill scale. Questions about why a specific commit was made, or how a
bug was found, are preferred: someone who only read the final code, or asked
an AI about it, cannot answer them well.
"""

import re
from collections import Counter
from datetime import datetime, timezone

from .analysis import STOP
from .util import git, one_line, quote_cut

# limits of the interview; the report declares both
MAX_FOLLOWUPS = 3  # deeper questions on a weak answer, one per topic
AI_ONLY_MIN = 6  # questions before an AI-only interview may end with enough evidence

# programming words that say nothing about a particular project
KEYWORDS = set(
    """def class return import from if else elif for while try except finally with as pass break continue
lambda yield none true false self this new var let const function public private protected static void int long
float double char bool boolean string str list dict set map vector auto struct enum case switch default
include define ifndef endif pragma namespace using template typename throw throws catch extends implements
package interface null undefined async await export require module exports println printf print len range
assert equal equals ok test tests expect should describe todo fixme""".split()
)
# an identifier of at least four characters
IDENT = re.compile(r"[A-Za-z_][A-Za-z0-9_]{3,}")
# commit subjects that report a fixed problem ("error on empty input", not "error classes") or a decision
FIX = re.compile(
    r"\b(fix|bug|crash|hang|wrong|broke|broken|leak|race|overflow|off by|lost)\w*|"
    r"\berrors?\s+(on|when|if|after|with|in|for)\b",
    re.I,
)
WHY = re.compile(
    r"\b(instead of|rather than|switch(ed)? to|replace[ds]?|move[ds]? to|so that|so the|refactor|keep .* as|"
    r"use .* for)\b",
    re.I,
)


class Question(object):
    """One question with what the judge needs to rate its answer (expected facts, target level)."""

    def __init__(
        self, qid, area, text, reason, project, repo, evidence, expected, level, kind, priority, followup=None
    ):
        self.id = qid
        self.area = area
        self.text = one_line(text, 280)
        self.reason = one_line(reason, 240)
        self.project = project
        self.repo = repo
        self.evidence = evidence
        self.expected = expected  # list of lowercase terms
        self.level = level  # target level 1-4
        self.kind = kind
        self.priority = priority  # lower = earlier
        self.followup = followup  # deeper question text on the same topic

    def to_suggestion(self):
        """The reply of suggest() for this question."""
        out = {"question": self.text, "reason": self.reason, "area": self.area, "project": self.project}
        if self.evidence:
            out["evidence"] = self.evidence
        return out


def diff_terms(repo_path, sha, limit=8):
    """Distinctive identifiers added by a commit (from + lines of its diff)."""
    out = git(repo_path, "show", "--format=", "--unified=0", "--no-color", sha, check=False)
    count = Counter()
    for line in out.split("\n"):
        if line.startswith("+") and not line.startswith("+++"):
            for tok in IDENT.findall(line):
                low = tok.lower()
                if low not in KEYWORDS and low not in STOP:
                    count[low] += 1
    return [t for t, _n in sorted(count.items(), key=lambda kv: (-kv[1], kv[0]))[:limit]]


def subject_terms(subject):
    """The content words of a commit subject."""
    return [w for w in re.findall(r"[a-z][a-z0-9_]+", subject.lower()) if w not in STOP and len(w) > 2]


def readme_terms(facts, limit=10):
    """The most frequent content words in the first 30 lines of the README."""
    path = facts.readme()
    if not path:
        return []
    text = " ".join((facts.repo.file_lines(path) or [])[:30])
    count = Counter(w for w in re.findall(r"[a-z][a-z0-9_]{3,}", text.lower()) if w not in STOP and w not in KEYWORDS)
    return [t for t, _n in sorted(count.items(), key=lambda kv: (-kv[1], kv[0]))[:limit]]


def key_function(facts, prefer_files=None):
    """(path, line, name, body_terms, size) of a central function, or None: one that is large, called from other
    places and, when prefer_files is given, in one of those files (the candidate's part of a team project)."""
    defn = re.compile(
        r"^\s*(?:def|function|func|fn|(?:public|private|protected|static|async|"
        r"\w+(?:<[^>]*>)?[\s*&]+)+)\s*([A-Za-z_]\w{3,})\s*\("
    )
    found = []
    skip_dir = re.compile(
        r"(^|/)(scripts?|demos?|examples?|bench\w*|docs?|tools?|vendor|third_party)(/|$)|(^|/)demo[^/]*$", re.I
    )
    paths = [p for p in facts.source_files() if not skip_dir.search(p) and not p.endswith((".h", ".hpp", ".hh"))]
    if not paths:
        paths = facts.source_files()
    for path in paths:
        lines = facts.repo.file_lines(path) or []
        for i, line in enumerate(lines, 1):
            m = defn.match(line)
            if not m:
                continue
            fname = m.group(1)
            if (
                fname.lower() in KEYWORDS
                or fname.startswith("test")
                or fname.lower() in ("main", "__init__", "setup", "run", "call", "get", "set", "init", "handle")
            ):
                continue
            # the body ends at the first line that is not indented deeper than the definition, closing brackets
            # and comments aside
            body = lines[i : i + 60]
            indent = len(line) - len(line.lstrip())
            size = 0
            for b in body:
                if (
                    b.strip()
                    and (len(b) - len(b.lstrip())) <= indent
                    and not b.strip().startswith(("}", ")", "#", "//"))
                    and size > 0
                ):
                    break
                size += 1
            if size < 6:
                continue
            terms = Counter(t.lower() for b in body[:size] for t in IDENT.findall(b) if t.lower() not in KEYWORDS)
            found.append([path, i, fname, [t for t, _ in terms.most_common(6)], size])
    if not found:
        return None
    names = {f[2] for f in found}
    calls = Counter()
    for path in facts.source_files():
        for line in facts.repo.file_lines(path) or []:
            for name in re.findall(r"([A-Za-z_]\w{3,})\s*\(", line):
                if name in names:
                    calls[name] += 1
    pref = set(prefer_files or [])

    def score(f):
        path, i, fname, _t, size = f
        used = calls[fname] - 1  # call sites besides the definition
        return ((path in pref) if pref else 0, min(size, 40) * (1 + min(used, 5)), -i, path)

    best = max(found, key=score)
    return best[0], best[1], best[2], best[3], best[4]


def build_bank(analyses, ranked, requirements, src, req_evidence):
    """All questions planned for the interview, sorted by priority.

    A priority is a small number for the kind of question (0 is the opening question) plus 10 for each place the
    project stands below the most relevant one.
    """
    bank = []

    def add(*args, **kw):
        bank.append(Question("q%02d" % (len(bank) + 1), *args, **kw))

    top = ranked[0] if ranked else None
    for rank_i, pa in enumerate(ranked):
        p, f = pa.project, pa.facts
        name = p.name
        base = rank_i * 10
        if f is None:
            add(
                "ownership",
                "Your resume lists %s but no repository is linked for it. What did you build in it, and how could "
                "someone check that?" % name,
                "No repository: ownership can only come from the conversation.",
                name,
                None,
                [src.resume(p.bullets[0])] if p.bullets and src.ok(src.resume(p.bullets[0])) else [],
                [w for b in p.bullets for w in re.findall(r"[a-z]{5,}", b.lower())][:8],
                2,
                "norepo",
                40 + base,
            )
            continue
        repo = f.name
        readme = f.readme()
        rev = [src.code(repo, readme, 1, min(8, len(f.repo.file_lines(readme) or [1])))] if readme else []
        # L1 opener for the most relevant project only
        if pa is top:
            add(
                "understanding",
                "In a few sentences, what does %s do, and what does a user give it and get back?" % name,
                "Opening question on the most relevant project: level 1 of the skill scale is what the project does.",
                name,
                repo,
                rev + [src.commit(repo, f.commits[-1].sha)],
                readme_terms(f),
                1,
                "overview",
                0,
                followup="Give one concrete input you tried on %s and exactly what it gave back." % name,
            )
        # flags: authorship questions
        for kind, text, ev in pa.flags:
            if kind == "no_commits":
                add(
                    "ownership",
                    "The history of %s shows no commit from your account. Which parts did you write, and how did "
                    "your code get into the repository?" % name,
                    "Ownership check: " + text,
                    name,
                    repo,
                    ev,
                    [],
                    2,
                    "no_commits",
                    5 + base,
                )
            elif kind == "bulk":
                c = pa.biggest
                add(
                    "ownership",
                    "Almost all of %s arrived in one commit ('%s', %s). How did the project develop before that "
                    "commit, and what was the first part that worked?" % (name, one_line(c.subject, 50), _when(c)),
                    "Ownership check: " + text,
                    name,
                    repo,
                    ev,
                    readme_terms(f, 6),
                    2,
                    "bulk",
                    4 + base,
                    followup="Which file of %s did you write first, and what did its first version do?" % name,
                )
            elif kind == "team":
                mine_files = Counter(fp for c in pa.mine_commits for fp, _a, _d in c.files)
                code = set(f.source_files())
                # the source file the candidate changed most often, never README.md
                main_file = next((fp for fp, _ in mine_files.most_common() if fp in code), "your main file")
                exp = sorted({t for c in pa.mine_commits for t in subject_terms(c.subject)})[:12]
                n_others = len(getattr(pa, "others", None) or [])
                add(
                    "ownership",
                    "%s committed to %s. Which parts did you write yourself, and how did your part connect to the rest?"
                    % ("Another person also" if n_others == 1 else "Several people", name),
                    "Ownership check: " + text,
                    name,
                    repo,
                    ev,
                    exp,
                    2,
                    "team",
                    6 + base,
                    followup="In your part of %s, what does %s do?" % (name, main_file),
                )
            elif kind == "early":
                add(
                    "ownership",
                    "The resume dates %s from earlier than its first commit. What did the work look like before that "
                    "commit, and where is it now?" % name,
                    "Ownership check: " + text,
                    name,
                    repo,
                    ev,
                    readme_terms(f, 6),
                    2,
                    "early",
                    13 + base,
                )
            elif kind == "provenance":
                p0 = pa.provenance[0]
                add(
                    "ownership",
                    'Parts of %s read like course or tutorial material, for example %s says "%s". Which parts came '
                    "from the course, and what did you change or add yourself?"
                    % (name, p0[0], quote_cut(p0[2].strip("/#*<!-> \t"), 80)),
                    "Ownership check: " + text,
                    name,
                    repo,
                    ev,
                    readme_terms(f, 6),
                    2,
                    "provenance",
                    3 + base,
                    followup="Name one file of %s that you changed from the course version, and what your change does."
                    % name,
                )
            elif kind == "span":
                add(
                    "ownership",
                    "The history of %s covers only a few days but the resume gives a longer period. How was the work "
                    "spread over that time?" % name,
                    "Ownership check: " + text,
                    name,
                    repo,
                    ev,
                    [],
                    2,
                    "span",
                    12 + base,
                )
        # contradicted claims
        for c in pa.claims:
            # a claim that course material contradicts is already asked about as "provenance"
            asked_already = c["why"].startswith("the repository reads as course")
            if c["status"] == "contradicted" and not asked_already:
                ev = [e for e in c["evidence"] if e["type"] in ("code", "commit", "build", "resume")]
                add(
                    "ownership",
                    'Your resume says: "%s". Where is this in the %s repository, and how does it work?'
                    % (quote_cut(c["claim"], 150), repo),
                    "Claim check: %s." % c["why"],
                    name,
                    repo,
                    ev,
                    [],
                    2,
                    "claim",
                    2 + base,
                )
        # commit-level why / bug questions on the candidate's own commits
        bulk_commit = getattr(pa, "biggest", None) if getattr(pa, "bulk", False) else None
        mine = [c for c in pa.mine_commits if c.ins > 0 and (bulk_commit is None or c is not bulk_commit)]
        mine = [c for c in mine if c.ins < 0.6 * max(1, f.total_ins())]
        fixes = [c for c in mine if FIX.search(c.subject)]
        whys = [c for c in mine if WHY.search(c.subject) and c not in fixes]
        for c in fixes[:2]:
            terms = diff_terms(f.repo.path, c.sha) + subject_terms(c.subject)
            add(
                "ownership",
                "In %s, your commit of %s says '%s'. How did you notice that problem, and what was the cause?"
                % (name, _when(c), one_line(c.subject, 80)),
                "A debugging story is hard to reconstruct from the final code alone.",
                name,
                repo,
                [src.commit(repo, c.sha)] + _diff_ev(src, f, c),
                terms[:10],
                3,
                "fix",
                8 + base,
                followup="Before the fix '%s', what exactly went wrong for a user? Give a concrete example."
                % one_line(c.subject, 60),
            )
        for c in whys[:2]:
            terms = diff_terms(f.repo.path, c.sha) + subject_terms(c.subject)
            add(
                "design_reasoning",
                "In %s, your commit of %s says '%s'. Why did you make that change, and what did it cost?"
                % (name, _when(c), one_line(c.subject, 80)),
                "Level 3 of the skill scale is why a trade-off was made; this one is recorded in the history.",
                name,
                repo,
                [src.commit(repo, c.sha)] + _diff_ev(src, f, c),
                terms[:10],
                3,
                "why",
                9 + base,
                followup="For '%s', what other option did you consider, and why did you not take it?"
                % one_line(c.subject, 60),
            )
        # how it works: a key function, in a team project one in a file the candidate changed
        mine_files = (
            [fp for c in getattr(pa, "mine_commits", []) for fp, _a, _d in c.files]
            if getattr(pa, "others", None)
            else None
        )
        kf = key_function(f, mine_files)
        if kf:
            path, line, fname, terms, size = kf
            add(
                "understanding",
                "In %s, what does %s in %s do, step by step, and what calls it?" % (name, fname, path),
                "Level 2 of the skill scale is how the project works; this is one of its largest functions.",
                name,
                repo,
                [src.code(repo, path, line, line + max(0, min(size, 40) - 1))],
                [fname.lower()] + terms,
                2,
                "how",
                10 + base,
                followup="What happens in %s when its input is empty or invalid?" % fname,
            )
        # extend / adapt
        add(
            "design_reasoning",
            _extend_question(name, f, requirements, pa),
            "Level 4 of the skill scale is adapting the project to a new constraint.",
            name,
            repo,
            rev or [src.commit(repo, f.commits[-1].sha)],
            readme_terms(f, 6),
            4,
            "extend",
            14 + base,
            followup="Which file or function of %s would you change first for that, and what would the new version do?"
            % name,
        )
        # build failure
        if pa.build and pa.build.get("status") == "failure":
            b = src.build_line(repo, r"error|Error|fatal|failed") or src.build(repo)
            add(
                "understanding",
                "The recorded build of %s failed (%s). Why does it fail, and how would you fix it?"
                % (name, one_line(b.get("quote", "build failed"), 90)),
                "The build result is part of the evidence; an author can usually explain a broken build quickly.",
                name,
                repo,
                [b],
                [w.lower() for w in IDENT.findall(b.get("quote", ""))][:6],
                2,
                "build",
                7 + base,
            )
    # job fit: must-have requirements with weak repository evidence first
    for i, req in enumerate(requirements):
        ev = req_evidence.get(i) or []
        proj = top.project.name if top else None
        repo = top.facts.name if top and top.facts else None
        jd_ev = [src.jd(req.text)] if src.ok(src.jd(req.text)) else []
        add(
            "job_fit",
            'The job asks for this: "%s" Where have you done that in your projects, and what would you do '
            "differently now?" % _ended(quote_cut(req.text, 150)),
            "Job fit: one level per concrete requirement; %s."
            % ("the repositories show related code" if ev else "the repositories show little for it"),
            proj,
            repo,
            jd_ev + ev[:1],
            [w for w in re.findall(r"[a-z]{4,}", req.label.lower()) if w not in STOP],
            2,
            "jobfit:%d" % i,
            (16 if req.must else 30) + (0 if not ev else 6) + i,
            followup="Name the file where you did that and what it does." if ev else None,
        )
    bank.sort(key=lambda q: (q.priority, q.id))
    return bank


def _when(c):
    """The author date of a commit, as "5 Mar 2024"."""
    d = datetime.fromtimestamp(c.adate, tz=timezone.utc)
    return "%d %s %d" % (d.day, d.strftime("%b"), d.year)


def _diff_ev(src, f, c):
    """A code evidence for the biggest file the commit touched that still exists on main."""
    for path, a, _d in sorted(c.files, key=lambda x: (-x[1], x[0])):
        lines = f.repo.file_lines(path)
        if lines:
            return [src.code(f.name, path, 1, min(len(lines), 30))]
    return []


def _extend_question(name, f, requirements, pa=None):
    """A new constraint that fits both the job and what this project actually does."""
    jd = " ".join(r.text.lower() for r in requirements)
    code = " ".join(" ".join((f.repo.file_lines(p) or [])[:400]) for p in f.source_files()[:40]).lower()
    stores = bool(re.search(r"\b(open\(|fopen|ofstream|json\.dump|writefile|sqlite|fsync|insert into|save)", code))
    serves = bool(re.search(r"\b(http|route|endpoint|listen\(|socket|request)", code))
    if ("cache" in jd or "redis" in jd) and serves:
        return (
            "If reads in %s became 100 times more frequent than writes, where would you add a cache, and how would "
            "you keep it from serving stale data?" % name
        )
    if serves and any(w in jd for w in ("concurren", "thread", "scale", "load", "api", "rest", "http")):
        return (
            "If %s had to serve many users at the same time, what would break first in the current code, and what "
            "would you change?" % name
        )
    if stores:
        return (
            "If the data in %s grew a hundred times and had to survive a crash mid-write, what would you change in "
            "how it is stored?" % name
        )
    return (
        "If %s had to handle input a hundred times larger, what would break first in the current code, and how would "
        "you change it?" % name
    )


def _ended(text):
    """A quoted sentence ends with a full stop unless it was cut (then it ends with the ellipsis)."""
    return text if text.endswith("\u2026") else text + "."
