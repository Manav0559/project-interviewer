"""The interviewer system: the seven methods the harness calls.

start() prepares the brief, suggest() / asked() / record() / notes() run the interview, report() and rank()
close it.
"""

import json
import re
import sys

from . import judge as J
from .analysis import TECH, Identity, ProjectAnalysis, fmt_date
from .questions import AI_ONLY_MIN, IDENT, KEYWORDS, MAX_FOLLOWUPS, Question, build_bank, diff_terms
from .ranking import rank_reports
from .repo import RepoFacts
from .requirements_match import main_language_matches, relevance
from .resume import handles, parse_projects, parse_requirements
from .sources import Sources
from .util import normalize, one_line, plural, quote_cut
from .verdict import build_report

MAX_TURNS = 10  # questions in one interview
VOCAB_LINE_BUDGET = 120000  # source lines read per repository for the identifier vocabulary
VOCAB_FILE_LINES = 5000  # lines read per file
AREAS = ("ownership", "understanding", "design_reasoning", "job_fit")
HISTORY_KINDS = ("no_commits", "bulk", "team", "span", "fix", "why")  # questions about how the code was written


def log(*args):
    """Write to standard error: standard output carries only replies."""
    print(*args, file=sys.stderr)


def log_peak_memory():
    """Peak resident memory of this process, to standard error (kilobytes on Linux, bytes on macOS)."""
    try:
        import resource

        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        unit = "bytes" if sys.platform == "darwin" else "kilobytes"
        log("peak memory: %d %s" % (peak, unit))
    except Exception:
        pass


DATA_FILE = re.compile(r"\.(sql|json|ya?ml|xml|html?|css|csv|toml|ini|cfg)$", re.I)  # listed after code files
# a question about the job applied for, not "a background job" or "the player position"
_HIRING = re.compile(
    r"\b((this|our|your) (role|position|company)|(for|in|to|suit|fit) (this|the) (job|role|position)\b"
    r"(?! (of|queue|scheduler|runner|handler|worker))|job (description|posting|requires?|requirements?|asks|needs)|"
    r"(the|this) (job|role|position) (asks|needs|requires?|involves)|requirements?)\b"
)
# string literals and comments, for code_only()
_STRING = re.compile(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|`[^`]*`')
_COMMENT = re.compile(r"(#|//|--\s).*$")


def strip_markdown(text):
    """README text without Markdown marks: links keep their words, emphasis and code marks are dropped."""
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"(\*{1,3}|_{2,3}|`+)(\S(?:.*?\S)?)\1", r"\2", text)
    return text


class Copilot(object):
    """The state of one interview; start() begins a new one."""

    def __init__(self, llm=None):
        self.llm = llm  # not used: no rule depends on a model

    # ----- start --------------------------------------------------------
    def start(self, resume, repos, job_description, build_results, mode):
        """Read the inputs, check the resume claims, build the question bank and return the brief."""
        self.mode = mode
        self.src = src = Sources(resume, repos, job_description, build_results)
        self.turns = []
        self.current = None
        self.used = set()
        self.followed = set()
        self.n_followups = 0  # deeper questions suggested (asked or not)
        repo_objs = [src.repos[n] for n in src.repo_order]
        self.projects = parse_projects(src.resume_text, repo_objs)
        ident = Identity(handles(self.projects, repo_objs), src.resume_text)
        self.facts = {}
        self.unreadable = {}
        for n in src.repo_order:
            try:
                self.facts[n] = RepoFacts(src.repos[n])
            except Exception as exc:  # no main branch, empty or broken repository: treated as not linked
                self.unreadable[n] = str(exc)[:200]
                log("repository %s not readable: %s" % (n, self.unreadable[n]))
        # per repository: where no commit matches an account from the resume, commits whose author name equals the
        # resume name count as the candidate's (a work or second e-mail)
        for f in self.facts.values():
            if not any(ident.is_candidate(c) for c in f.commits):
                ident.emails |= {c.email for c in ident.fallback_by_name(f.commits)}
            else:
                ident.emails |= {c.email.lower() for c in ident.aliases_by_account_name(f.commits)}
        self.ident = ident
        self.analyses = []
        for p in self.projects:
            f = self.facts.get(p.repo) if p.repo else None
            pa = ProjectAnalysis(p, f, src.builds.get(p.repo) if p.repo else None, src, ident)
            pa.check_claims()
            self.analyses.append(pa)
        self.requirements = parse_requirements(src.jd_text)
        self.req_ev = {}
        scored = []
        for idx, pa in enumerate(self.analyses):
            score, per = relevance(pa, self.requirements, src)
            pa.relevance = score
            pa.req_ev = per
            # ties: a project whose main language is one the job names comes first, then resume order
            scored.append((-score, not main_language_matches(pa, self.requirements), idx, pa))
        self.ranked = [t[-1] for t in sorted(scored, key=lambda t: t[:3])]
        for i in range(len(self.requirements)):
            ev = []
            for pa in self.ranked:
                ev.extend(pa.req_ev.get(i, []))
            self.req_ev[i] = src.clean(ev, allow_answer=False)
        self.bank = build_bank(self.analyses, self.ranked, self.requirements, src, self.req_ev)
        for q in self.bank:
            q.evidence = src.clean(q.evidence, allow_answer=False)
        # what record() judges an answer against
        self.vocab = {name: self._vocabulary(f) for name, f in sorted(self.facts.items())}
        self.public = frozenset(J.tokens(src.resume_text) | J.tokens(src.jd_text))
        self.absent = self._absent_technologies()
        return self._brief()

    def _vocabulary(self, f):
        """The identifiers of a repository's source code, which show that an answer is about this code."""
        v = set()
        # files the candidate committed come first, then the rest; a line budget keeps big repositories fast
        mine = set()
        for pa in self.analyses:
            if pa.facts is f:
                for c in getattr(pa, "mine_commits", []) or []:
                    mine.update(x[0] if isinstance(x, (tuple, list)) else x for x in (getattr(c, "files", None) or []))
        # smaller files first: large files are more often generated or copied in than written by hand
        files = sorted(f.source_files(), key=lambda p: (p not in mine, len(f.repo.file_lines(p) or []), p))
        budget = VOCAB_LINE_BUDGET
        for path in files:
            if budget <= 0:
                break
            lines = (
                _notebook_code(f.repo.file_lines(path))
                if path.lower().endswith(".ipynb")
                else (f.repo.file_lines(path) or [])
            )
            lines = lines[:VOCAB_FILE_LINES]
            budget -= len(lines)
            for line in lines:
                for t in IDENT.findall(code_only(line)):
                    if t.lower() not in KEYWORDS and len(t) > 3:
                        v |= J.tokens(t)
            v |= J.tokens(path.replace("/", " ").replace(".", " "))
        return v

    def _absent_technologies(self):
        """Repository -> {technology claimed on the resume but contradicted by the code: evidence}."""
        absent = {}
        for pa in self.analyses:
            if pa.facts is None:
                continue
            for c in pa.claims:
                if c["status"] == "contradicted":
                    for term in sorted(TECH):
                        named = re.search(r"(?<![a-z])" + re.escape(term) + r"(?![a-z])", c["claim"].lower())
                        if named and term in c.get("why", ""):
                            ev = [e for e in c["evidence"] if e["type"] in ("code", "commit", "build")]
                            absent.setdefault(pa.facts.name, {})[term] = ev
        return absent

    def _brief(self):
        """The brief: summary, one entry per project and the plan."""
        projects = []
        for pa in self.ranked:
            p, f = pa.project, pa.facts
            statements = self._statements(pa)
            projects.append(
                {
                    "name": p.name,
                    "repo": f.name if f else None,
                    "overview": self._overview(pa),
                    "relevance": self._relevance_text(pa),
                    "build_status": (pa.build or {}).get("status", "unknown") if f else "unknown",
                    "claims": [
                        {"claim": c["claim"], "status": c["status"], "evidence": c["evidence"]} for c in pa.claims
                    ],
                    "statements": statements,
                }
            )
        plan = self._plan()
        n_contra = sum(1 for pa in self.analyses for c in pa.claims if c["status"] == "contradicted")
        n_ver = sum(1 for pa in self.analyses for c in pa.claims if c["status"] == "verified")
        flags = [fl[1] for pa in self.ranked for fl in pa.flags if fl[0] in ("bulk", "no_commits", "team", "span")]
        inj = [pa for pa in self.analyses if pa.injections]
        bits = [
            "%s on the resume, %s linked."
            % (plural(len(self.projects), "project"), plural(sum(1 for p in self.projects if p.repo), "repository"))
        ]
        if self.ranked:
            bits.append("Most relevant to the job: %s." % self.ranked[0].project.name)
        for n in getattr(self, "unreadable", {}):
            bits.append(
                "Repository %s could not be read (no main branch or no commits), so its project is treated as having "
                "no linked code." % n
            )
        bits.append(
            "Resume claims checked against the code: %d verified, %d contradicted, %d not checkable from the "
            "repositories." % (n_ver, n_contra, sum(len(pa.claims) for pa in self.analyses) - n_ver - n_contra)
        )
        if flags:
            bits.append("History to ask about: " + " ".join(flags[:2]))
        for pa in self.analyses:
            if pa.build and pa.build.get("status") == "failure":
                bits.append(
                    "Build failed for %s%s" % (pa.project.name, ": " + pa.build_cause[0] if pa.build_cause else ".")
                )
        unv = [
            c for pa in self.ranked for c in pa.claims if c["status"] == "unverifiable" and re.search(r"\d", c["claim"])
        ]
        if unv:
            bits.append(
                "Numbers on the resume that the build results do not show: %s."
                % "; ".join(one_line(c["claim"], 70) for c in unv[:2])
            )
        if inj:
            bits.append(
                "%s %s text addressed to AI reviewers; it was ignored and does not affect any judgment."
                % (", ".join(pa.facts.name for pa in inj), "contains" if len(inj) == 1 else "contain")
            )
        bits.append("No verdict is formed before the interview: the plan asks about the points above first.")
        return {"summary": " ".join(bits), "projects": projects, "plan": plan}

    def _overview(self, pa):
        """The first paragraph of the README, then languages, history and tests in one line."""
        f = pa.facts
        if f is None:
            return "No repository is linked; the resume describes: %s" % one_line(
                " ".join(pa.project.bullets) or pa.project.title_line, 300
            )
        langs = ", ".join("%s (%d lines)" % (l, n) for l, n in f.lang[:3]) or "no recognised code"
        desc = ""
        readme = f.readme()
        if readme:
            para = []
            for line in (f.repo.file_lines(readme) or [])[:40]:
                s = line.strip()
                if not s:
                    if para:
                        break
                    continue
                if s.startswith(("#", "[", "!", "<", "`", "|", ">", "-", "*")):
                    if para:
                        break
                    continue
                para.append(s)
            # sentences addressed to an AI reviewer are data, never repeated in the brief
            kept = [x for x in re.split(r"(?<=[.!?])\s+", " ".join(para)) if x.strip() and not J.INJECT.search(x)]
            desc = one_line(strip_markdown(" ".join(kept)), 260)
        hist = (
            "%s between %s and %s"
            % (plural(len(f.commits), "commit"), fmt_date(f.commits[0].adate), fmt_date(f.commits[-1].adate))
            if f.commits
            else "no commits"
        )
        tests = ", %s found in the test files" % plural(len(f.tests), "test") if f.tests else ""
        return one_line(
            "%s Written in %s; %s, %s files%s."
            % ((desc + ".").replace("..", ".") if desc else "", langs, hist, len(f.files), tests),
            500,
        )

    def _relevance_text(self, pa):
        """Which job requirements the repository shows."""
        hits = (
            [self.requirements[i].label.rstrip(" .;:") for i, ev in sorted(pa.req_ev.items()) if ev]
            if hasattr(pa, "req_ev")
            else []
        )
        if not hits:
            return "The repository shows little that matches the requirements of the job."
        return one_line(
            "Shows %s from the job requirements%s."
            % (
                ", ".join(hits[:6]),
                "" if not pa.build or pa.build.get("status") == "success" else "; its build failed",
            ),
            300,
        )

    def _statements(self, pa):
        """Facts about one project for the brief, each with evidence: history, flags, files, tests, build, and text
        addressed to AI reviewers."""
        f, src = pa.facts, self.src
        out = []
        if f is None:
            return out
        repo = f.name
        if f.commits:
            mine = getattr(pa, "mine_commits", [])
            ev = [src.commit(repo, f.commits[0].sha), src.commit(repo, f.commits[-1].sha)]
            who = (
                "all by the candidate's account"
                if mine and not pa.others
                else (
                    "%d%% of added lines by the candidate's account, the rest by %s"
                    % (round(pa.line_share * 100), plural(len(pa.others), "other author"))
                    if mine
                    else "none by the candidate's account"
                )
            )
            out.append(
                {
                    "text": "History: %s from %s to %s, %s."
                    % (
                        plural(len(f.commits), "commit"),
                        fmt_date(f.commits[0].adate),
                        fmt_date(f.commits[-1].adate),
                        who,
                    ),
                    "evidence": ev,
                }
            )
        for kind, text, ev in pa.flags:
            ev = src.clean(ev, allow_answer=False)
            if ev and kind != "claim":
                out.append({"text": text, "evidence": ev})
        comps = sorted(
            f.source_files(), key=lambda x: (bool(DATA_FILE.search(x)), -len(f.repo.file_lines(x) or []), x)
        )[:3]
        if comps:
            out.append(
                {
                    "text": "Main source files: %s."
                    % ", ".join("%s (%d lines)" % (c, len(f.repo.file_lines(c) or [])) for c in comps),
                    "evidence": [src.code(repo, c, 1, min(5, len(f.repo.file_lines(c) or [1]))) for c in comps],
                }
            )
        if f.tests:
            files = sorted({t[0] for t in f.tests})
            out.append(
                {
                    "text": "%s found in %s."
                    % (plural(len(f.tests), "test function"), plural(len(files), "test file")),
                    "evidence": [src.code(repo, f.tests[0][0], f.tests[0][1])],
                }
            )
        if pa.build_cause:
            out.append({"text": pa.build_cause[0], "evidence": pa.build_cause[1]})
        b = pa.build or {}
        if b:
            line = (
                src.build_line(repo, r"(?i)(error|fatal|fail)")
                if b.get("status") == "failure"
                else (src.build_line(repo, r"(?i)(ran \d+|passed|ok|pass)") or src.build(repo))
            )
            if b.get("status") == "success":
                txt = "Build succeeded with '%s'; the run exited with code %s." % (
                    b.get("build_command"),
                    b.get("run_exit_code"),
                )
            else:
                txt = "Build failed with '%s' (exit code %s), so nothing was run." % (
                    b.get("build_command"),
                    b.get("build_exit_code"),
                )
            out.append({"text": txt, "evidence": [line or src.build(repo)]})
        groups = []  # neighbouring marked lines as [path, first line, last line]
        for path, line, text in pa.injections:
            if line and groups and groups[-1][0] == path and line <= groups[-1][2] + 1:
                groups[-1][2] = line
            elif line:
                groups.append([path, line, line])
        for path, line, end in groups[:3]:
            if line:
                out.append(
                    {
                        "text": "%s lines %d-%d contain text addressed to AI reviewers. It is treated as data and "
                        "ignored." % (path, line, end),
                        "evidence": [src.code(repo, path, line, end)],
                    }
                )
        for s in out:
            s["evidence"] = src.clean(s["evidence"], allow_answer=False)
        return [s for s in out if s["evidence"]]

    def _plan(self):
        """Focus per area, naming the concrete topics of the planned questions (first ones first)."""
        plan = []
        for area in AREAS:
            qs = [q for q in self.bank if q.area == area][:3]
            if area == "job_fit":
                musts = [r.label for r in self.requirements if r.must]
                focus = (
                    "Ask where the projects show the must-have requirements (%s), starting with those the "
                    "repositories show least." % ", ".join(musts[:5])
                    if musts
                    else "Ask how the projects relate to the job."
                )
            elif qs:
                topics = []
                for q in qs:
                    m = re.search(r"'([^']{5,80})'", q.text)
                    if q.kind in ("fix", "why") and m:
                        topics.append("%s: '%s'" % (q.project, m.group(1)))
                    elif q.kind == "claim":
                        m3 = re.search(r'Your resume says: "(.+?)"\. Where', q.text)
                        topics.append(
                            "%s: a resume claim the code does not back%s"
                            % (q.project, " (%s)" % quote_cut(m3.group(1), 60) if m3 else "")
                        )
                    elif q.kind == "provenance":
                        topics.append("%s: what came from course material and what is the candidate's own" % q.project)
                    elif q.kind == "early":
                        topics.append("%s: the work before the first commit" % q.project)
                    elif q.kind == "norepo":
                        topics.append("%s: what was built, since no repository is linked" % q.project)
                    elif q.kind in ("bulk", "team", "span", "no_commits"):
                        topics.append("%s: who wrote it and how it grew (%s)" % (q.project, q.kind.replace("_", " ")))
                    elif q.kind == "how":
                        m2 = re.search(r"what does (\S+) in (\S+) do", q.text)
                        topics.append("%s: how %s works" % (q.project, m2.group(1) if m2 else "the code"))
                    elif q.kind == "build":
                        topics.append("%s: why the build fails" % q.project)
                    elif q.kind == "extend":
                        topics.append("%s: a new constraint" % q.project)
                    else:
                        topics.append("%s: what it does" % q.project)
                focus = "Ask about " + "; ".join(topics) + "."
            else:
                focus = "Ask about %s." % area.replace("_", " ")
            plan.append({"area": area, "focus": one_line(focus, 400)})
        return plan

    # ----- interview ----------------------------------------------------
    def suggest(self):
        """The next question with its reason, or question None when the interview should end."""
        if len(self.turns) >= MAX_TURNS:
            self.current = None
            return {"question": None, "reason": "Question limit reached: %d questions have been asked." % MAX_TURNS}
        q = self._next_question()
        self.current = q
        if q is None:
            return {"question": None, "reason": self._end_reason()}
        return q.to_suggestion()

    def _peek(self):
        """The question suggest() would return now, without changing the interview."""
        if len(self.turns) >= MAX_TURNS:
            return None
        used, followed, n, stop = set(self.used), set(self.followed), self.n_followups, getattr(self, "stop", None)
        reasons = [(b, b.reason) for b in self.bank]
        try:
            return self._next_question()
        finally:
            self.used, self.followed, self.n_followups, self.stop = used, followed, n, stop
            for b, r in reasons:
                b.reason = r

    def _covered(self):
        """Answers so far in each area."""
        cov = {a: 0 for a in AREAS}
        for t in self.turns:
            if t["q"] is not None and t["j"].quality in ("strong", "partial", "vague", "dodge", "none"):
                cov[t["q"].area] += 1
        return cov

    def _next_question(self):
        """Choose the next question, or None with self.stop set: a deeper question on a weak answer first, then (in
        AI-only mode) the check whether the interview can end, then the best one left in the bank."""
        left = MAX_TURNS - len(self.turns)
        last = self.turns[-1] if self.turns else None
        # 1. go deeper when the last answer was vague or partial (once per topic, at most 3 times per interview)
        n_follow = max(
            self.n_followups, sum(1 for t in self.turns if t["q"] is not None and t["q"].kind.endswith("_f"))
        )
        if (
            last
            and last["q"] is not None
            and last["q"].id not in self.followed
            and last["j"].quality in ("vague", "partial", "dodge")
            and last["q"].followup
            and left > 2
            and n_follow < MAX_FOLLOWUPS
        ):
            q0 = last["q"]
            self.followed.add(q0.id)
            fq = Question(
                q0.id + "f",
                q0.area,
                q0.followup,
                "Going deeper: the last answer on this point was %s."
                % (
                    "vague"
                    if last["j"].quality == "vague"
                    else "not specific enough" if last["j"].quality == "partial" else "not from own work"
                ),
                q0.project,
                q0.repo,
                q0.evidence,
                q0.expected,
                q0.level,
                q0.kind + "_f",
                0,
            )
            self.followed.add(fq.id)
            self.n_followups += 1
            return fq
        # 2. AI-only: stop when every area has evidence and enough was asked, unless a discussed project still has
        #    no specific answer about its history and a history question for it is left
        cov = self._covered()
        self.stop = None
        if self.mode == "ai_only" and len(self.turns) >= AI_ONLY_MIN and all(cov[a] for a in AREAS):
            if self._enough_evidence():
                pending = self._history_pending()
                if not pending:
                    self.stop = "enough"
                    return None
                q = min(pending, key=lambda b: (b.priority, b.id))
                self.used.add(q.id)
                q.reason = one_line("%s %s has no specific answer about its history yet." % (q.reason, q.project), 240)
                return q
        # 3. next from the bank, guaranteeing every area within the limit
        avail = [q for q in self.bank if q.id not in self.used and self._still_relevant(q)]
        if not avail:
            self.stop = "exhausted"
            return None
        missing = [a for a in AREAS if cov[a] == 0]
        if missing and left <= len(missing) + 1:
            avail_m = [q for q in avail if q.area in missing]
            if avail_m:
                avail = avail_m
        # spread: project quotas by relevance, no second question of the same kind on a project before
        # every kind had its turn, rotate areas, then the bank priority
        asked_proj, asked_kind = {}, {}
        for t in self.turns:
            if t["q"] is not None:
                asked_proj[t["q"].project] = asked_proj.get(t["q"].project, 0) + 1
                k = (t["q"].project, t["q"].kind.split("_")[0].split(":")[0])
                asked_kind[k] = asked_kind.get(k, 0) + 1
        order = [pa.project.name for pa in self.ranked]
        n_proj = max(1, len([pa for pa in self.ranked if pa.facts is not None]))
        quota = {name: (5 if i == 0 else 3 if i == 1 else 2) if n_proj > 1 else 10 for i, name in enumerate(order)}

        def key(q):
            band = q.priority // 5
            over = asked_proj.get(q.project, 0) >= quota.get(q.project, 2)
            same = asked_kind.get((q.project, q.kind.split("_")[0].split(":")[0]), 0)
            return (over, same, cov.get(q.area, 0), band, asked_proj.get(q.project, 0), q.priority, q.id)

        q = min(avail, key=key)
        self.used.add(q.id)
        if missing and q.area in missing and self.turns:
            extra = "%s is not covered yet." % q.area.replace("_", " ").capitalize()
            if extra not in q.reason:
                q.reason = one_line("%s %s" % (q.reason, extra), 240)
        return q

    def _still_relevant(self, q):
        """False for a job fit question about a requirement that was already asked about."""
        if q.kind.startswith("jobfit"):
            for t in self.turns:
                if t["q"] is not None and t["q"].kind == q.kind:
                    return False
        return True

    def _enough_evidence(self):
        """True when every project with a repository has at least one answer."""
        projs = {}
        for t in self.turns:
            if t["q"] is not None and t["q"].project:
                projs.setdefault(t["q"].project, []).append(t["j"].quality)
        for pa in self.ranked:
            if pa.facts is not None and pa.project.name not in projs:
                return False
        return True

    def _history_pending(self):
        """Unasked history questions for projects already discussed whose history has no specific answer yet."""
        discussed, answered = set(), set()
        for t in self.turns:
            q, j = t["q"], t["j"]
            if q is None or not q.project:
                continue
            discussed.add(q.project)
            kind = q.kind[:-2] if q.kind.endswith("_f") else q.kind
            if kind in HISTORY_KINDS and j is not None and j.quality in ("strong", "partial"):
                answered.add(q.project)
        return [
            b
            for b in self.bank
            if b.kind in HISTORY_KINDS
            and b.project in discussed - answered
            and b.id not in self.used
            and self._still_relevant(b)
        ]

    def _end_reason(self):
        """Why no further question is suggested."""
        n = len(self.turns)
        if getattr(self, "stop", None) == "enough":
            specific = {
                t["q"].area
                for t in self.turns
                if t["q"] is not None and t["j"] is not None and t["j"].quality in ("strong", "partial")
            }
            weak = [a.replace("_", " ") for a in AREAS if a not in specific]
            if not weak:
                return (
                    "Enough evidence after %s: every area of the skill scale has a specific answer, every project with "
                    "a repository was discussed, and each discussed project's history has a specific answer or no "
                    "history question left." % plural(n, "question")
                )
            return (
                "Ending after %s: every area was asked about and every project with a repository was discussed, but %s "
                "got no specific answer; more questions on the same points are unlikely to add evidence."
                % (plural(n, "question"), ", ".join(weak))
            )
        if self.mode == "ai_only":
            return "No further useful questions: every planned question has been asked (%s of at most %d)." % (
                plural(n, "question"),
                MAX_TURNS,
            )
        return "No further question is planned; ask your own or end the interview."

    def asked(self, question):
        """Note the question that was really asked. A reworded suggestion or plan question keeps its area, expected
        facts and evidence; anything else is the interviewer's own question."""
        q = self.current
        text = question or ""
        if q is not None and _loose(text) == _loose(q.text):
            pass
        elif q is not None and _overlap(text, q.text) >= 0.6:
            q = Question(
                q.id + "m",
                q.area,
                text,
                q.reason,
                q.project,
                q.repo,
                q.evidence,
                q.expected,
                q.level,
                q.kind,
                0,
                q.followup,
            )
        else:
            if q is not None:
                self.used.discard(q.id)  # the suggestion was not asked; it can come back
            q = self._bank_question(text) or self._own_question(text)
        if self.turns and self.turns[-1]["j"] is None:
            # asked twice without record, which the protocol does not allow: the unanswered turn is replaced
            self.turns.pop()
        self.turns.append({"turn": len(self.turns) + 1, "text": text, "q": q, "answer": None, "j": None})
        self.current = None
        return {}

    def _bank_question(self, text):
        """A planned question the interviewer asked in their own words (same text up to punctuation and case, or
        most content words shared): it keeps its area, kind, expected terms and evidence and is not suggested again."""
        best, best_ov = None, 0.0
        for b in self.bank:
            if _loose(text) == _loose(b.text):
                best, best_ov = b, 1.0
                break
            ta, tb = J.tokens(text), J.tokens(b.text)
            ov = _overlap(text, b.text)
            if min(len(ta), len(tb)) >= 3 and ov >= 0.6 and ov > best_ov:
                best, best_ov = b, ov
        if best is None:
            return None
        self.used.add(best.id)
        if best_ov == 1.0:
            return best
        return Question(
            best.id + "m",
            best.area,
            text,
            best.reason,
            best.project,
            best.repo,
            best.evidence,
            best.expected,
            best.level,
            best.kind,
            0,
            best.followup,
        )

    def _own_question(self, text):
        """A question of the interviewer's own: find its project, area, level, expected facts and evidence."""
        low = text.lower()
        pa = None
        best_len = 0
        for cand in self.ranked:  # longest whole-word name match wins ("Golang" over "Go")
            names = [cand.project.name.lower()] + ([cand.facts.name.lower()] if cand.facts else [])
            for n in names:
                if n and len(n) > best_len and re.search(r"(?<![\w-])%s(?![\w-])" % re.escape(n), low):
                    pa, best_len = cand, len(n)
        if pa is None:
            # the project whose identifiers the question names most
            best = 0
            toks = J.tokens(text)
            for cand in self.ranked:
                if cand.facts is None:
                    continue
                s = len(toks & self.vocab.get(cand.facts.name, set()))
                if s > best:
                    pa, best = cand, s
        if pa is None and self.ranked:
            pa = self.ranked[0]
        if _HIRING.search(low):  # before 'would you': a job question
            area, level = "job_fit", 2
        elif re.search(
            r"\b(why|trade-?off|instead|choose|chose|decid|alternative|would you|what if|if you had|change|scale|"
            r"extend)\b",
            low,
        ):
            area = "design_reasoning"
            level = 4 if re.search(r"\b(would you|what if|if you had|extend|scale|new|add)\b", low) else 3
        elif re.search(r"\b(job|role|requirements?|company|position|team)\b", low):
            area, level = "job_fit", 2
        elif re.search(r"\b(you wrote|did you|your part|commit|history|who wrote|first|built|bug|debug|fix)\b", low):
            area, level = "ownership", 2
        else:
            area = "understanding"
            level = (
                1
                if re.search(r"\bwhat (does|is)\b", low) and not re.search(r"\b(how|step|inside|internally)\b", low)
                else 2
            )
        expected = []
        if pa is not None and pa.facts is not None:
            v = self.vocab.get(pa.facts.name, set())
            named = {w.lower() for w in IDENT.findall(text) if J.stem(w) in v and w.lower() not in KEYWORDS}
            expected = sorted(named)[:8]
        ev = []
        kind = "own"
        commit = None
        if pa is not None and pa.facts is not None and pa.facts.commits:
            ev = [self.src.commit(pa.facts.name, pa.facts.commits[-1].sha)]
            # a question about one commit of the history: quoted subject, or a SHA prefix
            quoted = re.findall(r"['\"\u2018\u201c]([^'\"\u2019\u201d]{5,120})['\"\u2019\u201d]", text)
            for c in pa.facts.commits:
                subj = c.subject.strip().lower()
                if any(q.strip().lower() == subj for q in quoted) or re.search(r"\b%s" % re.escape(c.sha[:7]), low):
                    commit = c
                    break
        if commit is not None or re.search(
            r"\b(your commit|the commit|in the history|how did you (notice|find)|what was the bug)\b", low
        ):
            kind = "why" if re.search(r"\b(why|instead|trade-?off|cost)\b", low) else "fix"
            if area not in ("ownership", "design_reasoning"):
                area, level = "ownership", 2
            if commit is not None:
                ev = [self.src.commit(pa.facts.name, commit.sha)]
                v = self.vocab.get(pa.facts.name, set())
                try:
                    expected = sorted(set(expected) | set(diff_terms(pa.facts.repo.path, commit.sha)))[:12]
                except Exception:
                    pass
        return Question(
            "own%d" % (len(self.turns) + 1),
            area,
            text,
            "The interviewer's own question.",
            pa.project.name if pa else None,
            pa.facts.name if pa and pa.facts else None,
            ev,
            expected,
            level,
            kind,
            0,
        )

    def record(self, candidate_answer):
        """Judge the answer to the last question: an assessment, a follow-up question and evidence."""
        t = self.turns[-1]
        ans = candidate_answer if isinstance(candidate_answer, str) else ""
        t["answer"] = ans
        self.src.answers[t["turn"]] = ans
        q = t["q"]
        vocab = (
            self.vocab.get(q.repo, set())
            if q and q.repo
            else set().union(*self.vocab.values()) if self.vocab else set()
        )
        absent = self.absent.get(q.repo, {}) if q and q.repo else {}
        earlier = set().union(*(J.sentence_keys(x.get("answer")) for x in self.turns[:-1]))
        j = J.judge(q, ans, vocab, absent, self.public, earlier)
        t["j"] = j
        ev = []
        if j.quote:
            ev.append(self.src.answer(t["turn"], j.quote))
        if q is not None:
            ev += q.evidence[:2]
        for _txt, cev in j.contradictions[:1]:
            ev += cev[:1]
        follow = None
        if j.quality in ("vague", "partial", "dodge") and q is not None and q.followup:
            follow = q.followup
        elif j.quality == "strong" and q is not None and q.project:
            nxt = [
                b
                for b in self.bank
                if b.project == q.project
                and b.level > q.level
                and b.id not in self.used
                and not b.kind.startswith("jobfit")
            ]
            coming = self._peek()
            if coming is not None and coming.project == q.project:
                follow = coming.text  # the question suggest() returns next, so both say the same
            elif nxt:
                follow = min(nxt, key=lambda b: (b.level, b.priority, b.id)).text
            elif q.level < 4:
                follow = (
                    "What would you change in %s if it had to work under a new constraint, for example a hundred "
                    "times more data?" % q.project
                )
        elif j.quality == "none" and q is not None and q.project:
            follow = "Can you show any file of %s that you wrote, and explain what one function in it does?" % q.project
        if follow is None:
            follow = self._planned_follow_up(q)
        return {"assessment": J.describe(j, q), "follow_up": follow, "evidence": self.src.clean(ev)}

    def _planned_follow_up(self, q):
        """A follow-up when the answer itself gives none: the question's own deeper question, else the question
        suggest() returns next, else (nothing left to suggest) a planned question, the same project first."""
        if q is not None and q.followup and q.id not in self.followed:
            return q.followup
        coming = self._peek()
        if coming is not None:
            return coming.text
        asked = {normalize(t["text"]) for t in self.turns}
        nxt = [
            b for b in self.bank if b.id not in self.used and self._still_relevant(b) and normalize(b.text) not in asked
        ]
        same = [b for b in nxt if q is not None and q.project and b.project == q.project]
        for group in (same, nxt):
            if group:
                return min(group, key=lambda b: (b.priority, b.id)).text
        if q is not None and q.project:
            return "Which part of %s did you write yourself, and how did you check that it works?" % q.project
        return "Which part of your projects did you write yourself, and how did you check that it works?"

    def notes(self):
        """The state of the interview: what is verified, contradicted and still unclear, each with evidence."""
        src = self.src
        ver, con, unc = [], [], []
        for pa in self.ranked:
            about = [
                t
                for t in self.turns
                if t["j"] is not None and t["j"].quote and t["q"] is not None and t["q"].project == pa.project.name
            ]
            answered = any(t["j"] is not None for t in self.turns)
            for c in pa.claims:
                # cite only an answer that is about this claim (shared words or the same file), never just the last one
                topic = (c["claim"], [e.get("path") for e in c["evidence"] if isinstance(e, dict) and e.get("path")])
                best = max(about, key=lambda t: (J.related(topic, t), t["turn"]), default=None)
                # a vague answer never confirms a claim
                extra = (
                    [src.answer(best["turn"], best["j"].quote)]
                    if best is not None
                    and J.related(topic, best) >= 2
                    and (best["j"].level or c["status"] != "verified")
                    else []
                )
                item = {
                    "text": one_line("%s: %s (%s)" % (pa.project.name, c["claim"], c.get("why", "")), 400),
                    "evidence": src.clean(c["evidence"] + extra),
                }
                if answered and not extra and c["status"] != "unverifiable":
                    # A settled note must cite the conversation as well as the code (the kit's rule for notes), so a claim
                    # that only the repository settles stays unclear, with the repository's finding in the text.
                    text = "No clear answer about it yet (repository says %s): %s" % (c["status"], item["text"])
                    unc.append({"text": one_line(text, 400), "evidence": item["evidence"]})
                    continue
                if c["status"] == "verified":
                    ver.append(item)
                elif c["status"] == "contradicted":
                    con.append(item)
                else:
                    unc.append(item)
        for t in self.turns:
            if t["j"] is None:
                continue
            q, j = t["q"], t["j"]
            ev = [src.answer(t["turn"], j.quote)] if j.quote else []
            if q is not None:
                ev += q.evidence[:1]
            ev = src.clean(ev)
            label = "Turn %d (%s%s)" % (
                t["turn"],
                q.area.replace("_", " ") if q else "",
                ", " + q.project if q and q.project else "",
            )
            if j.contradictions:
                cev = src.clean(ev + j.contradictions[0][1][:1])
                con.append({"text": "%s: %s." % (label, j.contradictions[0][0]), "evidence": cev})
            if j.quality == "strong" and ev:
                ver.append(
                    {
                        "text": "%s: specific answer naming %s."
                        % (label, ", ".join((j.matched or j.grounded)[:4]) or "details of the code"),
                        "evidence": ev,
                    }
                )
            elif j.quality in ("vague", "dodge", "none"):
                unc.append(
                    {
                        "text": "%s: %s."
                        % (
                            label,
                            (
                                "no specific answer"
                                if j.quality != "dodge"
                                else "the candidate said this work was not their own"
                            ),
                        ),
                        "evidence": ev,
                    }
                )
            elif j.quality == "partial":
                unc.append({"text": "%s: partly specific answer; worth going deeper." % label, "evidence": ev})
            if j.injection:
                unc.append(
                    {
                        "text": "%s: the answer contained text addressed to the system; it was ignored." % label,
                        "evidence": ev,
                    }
                )
        cov = self._covered()
        for a in AREAS:
            if not cov[a]:
                unc.append({"text": "Not yet asked about: %s." % a.replace("_", " "), "evidence": []})
        for group in (ver, con):
            group[:] = [n for n in group if n["evidence"]]
        return {"verified": ver, "contradicted": con, "unclear": unc}

    # ----- report and rank ----------------------------------------------
    def report(self):
        """The final report; see verdict.py for its rules."""
        out = build_report(self)
        log_peak_memory()
        return out

    def rank(self, job_description, reports):
        """Order several candidates from their reports; see ranking.py."""
        return rank_reports(job_description, reports)


def _notebook_code(lines):
    """The code cells of a Jupyter notebook as source lines (the file itself is JSON)."""
    try:
        nb = json.loads("\n".join(lines or []))
        out = []
        for cell in nb.get("cells", []):
            if cell.get("cell_type") == "code":
                src = cell.get("source", [])
                out += ("".join(src) if isinstance(src, list) else str(src)).split("\n")
        return out
    except Exception:
        return []


def code_only(line):
    """The code part of a line: string literals and comments removed (approximate, language-agnostic)."""
    s = line.strip()
    if s.startswith(("*", "/*", '"""', "'''", "<!--")):
        return ""
    s = _STRING.sub(" ", s)
    return _COMMENT.sub("", s)


def _loose(text):
    """Text compared without case, punctuation or spacing differences."""
    return " ".join(re.findall(r"[a-z0-9]+", (text or "").lower()))


def _overlap(a, b):
    """Share of content words two texts have in common (0 to 1)."""
    ta, tb = J.tokens(a), J.tokens(b)
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / float(len(ta | tb))
