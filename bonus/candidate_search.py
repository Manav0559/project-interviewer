"""Candidate search from a job description (optional feature; the only part of the system that uses the internet).

  python3 -m bonus.candidate_search JOB.md [--limit 10] [--out DIR] [--cache DIR] [--offline]

Steps
  1. Read the job description. Refuse it, with the reasons, when it is too vague to search for: fewer than two
     requirements that name something checkable (a language, a technology or a concrete skill).
     Otherwise keep the must-have and good-to-have requirements and the checkable terms of each.
  2. Search public GitHub repositories (REST search API) for projects that show the must-have terms.
     The owners of those repositories (personal accounts only) are the people found.
  3. Verify each person against their own repository, the same way the interviewer checks a candidate:
       - authorship: the person made most of the commits (contributors API), the repository is not a fork,
         and the history is spread over time rather than one upload;
       - requirements: languages (languages API), dependency files and file paths of the repository
         (git tree and file contents) show the terms of each requirement; every match links to the file.
     A person is "verified" when authorship holds and at least one must-have is shown, "unclear" when the
     history is too thin to decide, and "rejected" otherwise. Every decision lists its reasons.
  4. Write candidates.json and candidates.md: public profile link, the repository, the requirements shown with
     links, the reasons. No e-mail address, real name, location or other personal data is collected or stored.

Only public data, read through GitHub's documented REST API, with a fixed User-Agent, a token if GITHUB_TOKEN is
set, and pauses when the rate limit says so. Every response is cached on disk, so a second run makes no request;
--offline answers only from the cache (used by the tests). Results are sorted, so the same responses give the
same output.
"""
import argparse, base64, datetime, hashlib, json, os, re, sys, time, urllib.error, urllib.parse, urllib.request

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from interviewer.resume import parse_requirements   # noqa: E402
from interviewer.analysis import TECH               # noqa: E402

API = "https://api.github.com"
UA = "candidate-search/1.0 (public repository metadata only)"

# languages GitHub reports, as written in job descriptions
LANGS = {"python": "Python", "java": "Java", "javascript": "JavaScript", "typescript": "TypeScript", "go": "Go",
         "golang": "Go", "rust": "Rust", "c++": "C++", "cpp": "C++", "c#": "C#", "kotlin": "Kotlin", "swift": "Swift",
         "ruby": "Ruby", "php": "PHP", "scala": "Scala", "sql": "SQL", "html": "HTML", "css": "CSS", "dart": "Dart",
         "r": "R", "c": "C", "shell": "Shell", "bash": "Shell", "elixir": "Elixir", "haskell": "Haskell"}
# concrete skills that are visible in a repository: term -> regex over file paths and dependency files
SKILLS = {"sql": r"\.sql$|sqlite|postgres|mysql|psycopg|sqlalchemy|knex|prisma|jdbc",
          "etl": r"etl|pipeline|extract|ingest|airflow|luigi|dagster|prefect",
          "testing": r"(^|/)(tests?|__tests__|spec)/|_test\.|\.test\.|\.spec\.|test_|pytest|junit|jest|mocha|vitest",
          "tests": r"(^|/)(tests?|__tests__|spec)/|_test\.|\.test\.|\.spec\.|test_|pytest|junit|jest|mocha|vitest",
          "unit tests": r"(^|/)(tests?|__tests__|spec)/|_test\.|\.test\.|\.spec\.|test_|pytest|junit|jest",
          "rest": r"flask|fastapi|django|express|spring|gin-gonic|actix|axum|routes?|controllers?|openapi",
          "api": r"flask|fastapi|django|express|spring|gin-gonic|actix|axum|routes?|controllers?|openapi",
          "csv": r"\.csv$|csv", "json": r"\.json$", "cron": r"cron|schedule|airflow|systemd|\.github/workflows/",
          "ci": r"\.github/workflows/|\.gitlab-ci|jenkinsfile|\.circleci",
          "data quality": r"great_expectations|pandera|validat|quality|check",
          "concurrency": r"thread|async|tokio|goroutine|asyncio|concurrent|mutex",
          "machine learning": r"sklearn|scikit|torch|tensorflow|keras|xgboost|lightgbm",
          "pandas": r"pandas", "numpy": r"numpy", "linux": r"\.sh$|makefile|dockerfile",
          "git": r"\.gitignore$|\.github/"}
for _t, _rx in TECH.items():
    SKILLS.setdefault(_t, _rx)
# words that say nothing checkable about a person
VAGUE = re.compile(r"\b(rock ?star|ninja|guru|passionate|self[- ]starter|team player|fast learner|go[- ]getter|"
                   r"hard[- ]working|good communication|wear many hats|hit the ground running|positive attitude)\b", re.I)
DEP_FILES = ("requirements.txt", "pyproject.toml", "setup.py", "Pipfile", "package.json", "go.mod", "Cargo.toml",
             "pom.xml", "build.gradle", "build.gradle.kts", "Gemfile", "composer.json")
MIN_SHARE = 0.6        # share of the commits made by the person
MIN_COMMITS = 8        # fewer commits: the history is too thin to judge authorship
MIN_SPAN_DAYS = 30     # first to last commit: shorter histories are a burst, not a project grown over time
MAX_PER_DAY = 15       # more commits per active day than this looks like a bulk or generated history


# ---------------------------------------------------------------- step 1: the job description
def terms_of(text):
    """Checkable terms named in one requirement: languages and concrete skills."""
    low = " " + text.lower() + " "
    found = []
    for t in sorted(set(LANGS) | set(SKILLS), key=lambda x: (-len(x), x)):
        if t in ("r", "c", "go"):
            # short names count only as written ("R", "C", "Go"), and not inside words like "go-getter" or "C++"
            if re.search(r"(?<![A-Za-z0-9-])%s(?![A-Za-z0-9+#-])" % {"r": "R", "c": "C", "go": "Go"}[t], text):
                found.append(t)
            continue
        if re.search(r"(?<![a-z0-9])%s(?![a-z0-9+#])" % re.escape(t), low):   # a whole word, not "sql" inside "postgresql"
            found.append(t)
    return found


def assess(jd_text):
    reqs = parse_requirements(jd_text)
    must, nice, vague = [], [], []
    for r in reqs:
        terms = terms_of(r.text)
        item = {"text": r.text, "terms": terms}
        if not terms:
            vague.append(r.text)
            continue
        (must if r.must else nice).append(item)
    reasons = []
    if not reqs:
        reasons.append("no requirements are listed")
    if len(must) + len(nice) < 2:
        reasons.append("fewer than two requirements name a language, technology or concrete skill (%d found)" % (len(must) + len(nice)))
    if not must and nice:
        reasons.append("no must-have requirement names something checkable")
    buzz = sorted(set(m.group(0).lower() for m in VAGUE.finditer(jd_text)))
    if reasons and buzz:
        reasons.append("the description relies on words that cannot be checked: %s" % ", ".join(buzz))
    return {"refused": bool(reasons), "reasons": reasons, "must": must, "nice": nice, "too_vague_requirements": vague}


# ---------------------------------------------------------------- GitHub access (cached, polite)
class GitHub(object):
    def __init__(self, cache, offline=False, token=None):
        self.cache, self.offline, self.token, self.calls = cache, offline, token, 0
        os.makedirs(cache, exist_ok=True)

    def get(self, path, raw=False):
        url = path if path.startswith("http") else API + path
        key = os.path.join(self.cache, hashlib.sha256(url.encode()).hexdigest()[:24] + ".json")
        if os.path.exists(key):
            return json.load(open(key))["body"]
        if self.offline:
            return None
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/vnd.github+json"})
        if self.token:
            req.add_header("Authorization", "Bearer " + self.token)
        for attempt in range(3):
            try:
                self.calls += 1
                with urllib.request.urlopen(req, timeout=30) as r:
                    body = json.loads(r.read().decode("utf-8", "replace"))
                    left = r.headers.get("X-RateLimit-Remaining")
                    if left is not None and int(left) <= 1:
                        self._wait(r.headers.get("X-RateLimit-Reset"))
                break
            except urllib.error.HTTPError as e:
                if e.code in (403, 429) and attempt < 2:
                    self._wait(e.headers.get("X-RateLimit-Reset"), e.headers.get("Retry-After"))
                    continue
                body = None if e.code in (404, 409, 451) else {"error": e.code}
                break
            except (urllib.error.URLError, OSError) as e:
                if attempt == 2:
                    raise SystemExit("network error for %s: %s" % (url, e))
                time.sleep(2 ** attempt)
        if not (isinstance(body, dict) and "error" in body):      # errors (rate limit, server) are never cached
            json.dump({"url": url, "body": body}, open(key, "w"))
        return body

    @staticmethod
    def _wait(reset, retry_after=None):
        now = time.time()
        wait = float(retry_after) if retry_after else max(1.0, float(reset or now + 60) - now + 1)
        if wait > 900:
            raise SystemExit("GitHub rate limit: next requests allowed in %d s; run again later (responses so far are cached)" % wait)
        time.sleep(wait)


# ---------------------------------------------------------------- step 2: search
def queries(plan):
    """Search queries: the main language of the must-haves, with one concrete topic term each."""
    terms = [t for r in plan["must"] for t in r["terms"]] + [t for r in plan["nice"] for t in r["terms"]]
    langs = [LANGS[t] for t in terms if t in LANGS and LANGS[t] not in ("SQL", "HTML", "CSS", "Shell")]
    lang = langs[0] if langs else None
    topics = []
    for t in terms:
        if t not in LANGS and t not in topics and t not in ("tests", "testing", "unit tests", "git", "json", "linux", "api"):
            topics.append(t)
    since = (datetime.date.today() - datetime.timedelta(days=730)).isoformat()
    base = "fork:false is:public pushed:>%s size:50..50000" % since + (" language:%s" % lang if lang else "")
    out = ["%s %s in:name,description,readme" % (t, base) for t in topics[:4]] or [base + " stars:1..200"]
    return out


def search(gh, plan, per_query=30):
    found = {}
    for q in queries(plan):
        res = gh.get("/search/repositories?" + urllib.parse.urlencode({"q": q, "sort": "updated", "per_page": per_query}))
        for it in (res or {}).get("items", []) or []:
            owner = it.get("owner") or {}
            if owner.get("type") != "User" or it.get("fork") or it.get("archived"):
                continue
            found.setdefault(owner["login"], []).append(it["full_name"])
    return {k: sorted(set(v)) for k, v in sorted(found.items())}


# ---------------------------------------------------------------- step 3: verify
def verify(gh, login, full_name, plan):
    reasons, shown = [], []
    repo = gh.get("/repos/%s" % full_name) or {}
    if repo.get("fork"):
        return dict(status="rejected", reasons=["the repository is a fork"], shown=[])
    contrib = gh.get("/repos/%s/contributors?per_page=100" % full_name) or []
    total = sum(c.get("contributions", 0) for c in contrib if isinstance(c, dict))
    mine = sum(c.get("contributions", 0) for c in contrib if isinstance(c, dict) and (c.get("login") or "").lower() == login.lower())
    share = mine / float(total) if total else 0.0
    commits = gh.get("/repos/%s/commits?author=%s&per_page=100" % (full_name, urllib.parse.quote(login))) or []
    dates = sorted(c["commit"]["author"]["date"][:10] for c in commits if isinstance(c, dict) and c.get("commit"))
    span = (datetime.date.fromisoformat(dates[-1]) - datetime.date.fromisoformat(dates[0])).days if dates else 0
    authorship = "ok"
    if total and share < MIN_SHARE:
        authorship = "no"
        reasons.append("made %d of %d commits (%.0f%%, below %.0f%%)" % (mine, total, share * 100, MIN_SHARE * 100))
    elif mine < MIN_COMMITS or span < MIN_SPAN_DAYS:
        authorship = "thin"
        reasons.append("history too thin to judge authorship: %d commits over %d days (needs %d over %d)" % (
            mine, span, MIN_COMMITS, MIN_SPAN_DAYS))
    elif len(commits) / float(len(set(dates)) or 1) > MAX_PER_DAY:
        authorship = "thin"
        reasons.append("burst history: %d commits on %d active days (more than %d a day)" % (len(commits), len(set(dates)), MAX_PER_DAY))
    else:
        reasons.append("made %d of %d commits (%.0f%%) over %d days" % (mine, total, share * 100, span))
    # what the repository shows
    langs = gh.get("/repos/%s/languages" % full_name) or {}
    branch = repo.get("default_branch") or "HEAD"
    tree = gh.get("/repos/%s/git/trees/%s?recursive=1" % (full_name, urllib.parse.quote(branch))) or {}
    paths = [t["path"] for t in tree.get("tree", []) if t.get("type") == "blob"]
    paths = [p for p in paths if not re.search(r"(^|/)(node_modules|vendor|third_party|dist|build|target|venv|docs?)/", p)
             and not re.search(r"\.(md|rst|txt|adoc)$", p, re.I) or os.path.basename(p) in DEP_FILES]
    deps = {}
    for p in sorted(p for p in paths if os.path.basename(p) in DEP_FILES)[:4]:
        c = gh.get("/repos/%s/contents/%s?ref=%s" % (full_name, urllib.parse.quote(p), urllib.parse.quote(branch))) or {}
        if c.get("encoding") == "base64":
            deps[p] = base64.b64decode(c.get("content", "")).decode("utf-8", "replace")
    blob = "https://github.com/%s/blob/%s/" % (full_name, branch)
    for kind, reqs in (("must", plan["must"]), ("nice", plan["nice"])):
        for r in reqs:
            ev = []
            for t in r["terms"]:
                if t in LANGS and LANGS[t] in langs:
                    ev.append({"term": t, "what": "%s is a language of the repository" % LANGS[t],
                               "link": "https://github.com/%s" % full_name})
                    continue
                rx = re.compile(SKILLS.get(t, re.escape(t)), re.I | re.M)
                hit = next((p for p in sorted(paths) if rx.search(p)), None)
                if hit:
                    ev.append({"term": t, "what": "file %s" % hit, "link": blob + urllib.parse.quote(hit)})
                    continue
                dhit = next(((p, i) for p, txt in sorted(deps.items()) for i, line in enumerate(txt.split("\n"), 1) if rx.search(line)), None)
                if dhit:
                    ev.append({"term": t, "what": "%s line %d" % dhit, "link": blob + urllib.parse.quote(dhit[0]) + "#L%d" % dhit[1]})
            seen = set()
            ev = [e for e in ev if not (e["link"] in seen or seen.add(e["link"]))]   # one link once
            if ev:
                shown.append({"requirement": r["text"], "kind": kind, "evidence": ev})
    n_must = sum(1 for s in shown if s["kind"] == "must")
    if authorship == "no":
        status = "rejected"
    elif not n_must:
        status = "rejected"
        reasons.append("no must-have requirement is shown in the repository")
    elif authorship == "thin":
        status = "unclear"
    else:
        status = "verified"
    reasons.append("%d of %d must-have and %d of %d good-to-have requirements shown" % (
        n_must, len(plan["must"]), len(shown) - n_must, len(plan["nice"])))
    return dict(status=status, reasons=reasons, shown=shown, share=round(share, 2), commits=mine, span_days=span)


def run(jd_text, gh, limit=10, per_query=30):
    plan = assess(jd_text)
    out = {"plan": plan, "candidates": []}
    if plan["refused"]:
        return out
    for login, repos in search(gh, plan, per_query).items():
        best = None
        for full in repos[:2]:
            v = verify(gh, login, full, plan)
            score = (v["status"] == "verified", 2 * sum(s["kind"] == "must" for s in v["shown"]) + sum(s["kind"] == "nice" for s in v["shown"]))
            if best is None or score > best[0]:
                best = (score, full, v)
        if best:
            score, full, v = best
            out["candidates"].append(dict(login=login, profile="https://github.com/%s" % login,
                                          repository="https://github.com/%s" % full, score=score[1], **v))
    order = {"verified": 0, "unclear": 1, "rejected": 2}
    out["candidates"].sort(key=lambda c: (order[c["status"]], -c["score"], c["login"].lower()))
    shortlist = [c for c in out["candidates"] if c["status"] != "rejected"][:limit]
    out["shortlist"] = [c["login"] for c in shortlist]
    return out


def markdown(res):
    p = res["plan"]
    if p["refused"]:
        return "# Job description refused\n\n" + "\n".join("- " + r for r in p["reasons"]) + "\n"
    md = ["# Candidates worth reaching out to", "", "Must-have:"] + ["- %s  (checked: %s)" % (r["text"], ", ".join(r["terms"])) for r in p["must"]]
    md += ["", "Good to have:"] + ["- %s  (checked: %s)" % (r["text"], ", ".join(r["terms"])) for r in p["nice"]]
    if p["too_vague_requirements"]:
        md += ["", "Not searchable (nothing checkable named):"] + ["- " + t for t in p["too_vague_requirements"]]
    md += ["", "| status | profile | repository | score | why |", "|---|---|---|---|---|"]
    for c in res["candidates"]:
        md.append("| %s | %s | %s | %d | %s |" % (c["status"], c["profile"], c["repository"], c["score"], "; ".join(c["reasons"])))
    md += ["", "Evidence per verified or unclear candidate:"]
    for c in res["candidates"]:
        if c["status"] == "rejected":
            continue
        md.append("\n## %s" % c["login"])
        for s in c["shown"]:
            md.append("- (%s) %s" % (s["kind"], s["requirement"]))
            md += ["  - %s: %s" % (e["what"], e["link"]) for e in s["evidence"]]
    return "\n".join(md) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("job_description")
    ap.add_argument("--limit", type=int, default=10)
    ap.add_argument("--per-query", type=int, default=30)
    ap.add_argument("--out", default="candidate_search_out")
    ap.add_argument("--cache", default=os.path.join(os.path.expanduser("~"), ".cache", "candidate_search"))
    ap.add_argument("--offline", action="store_true", help="answer only from the cache")
    a = ap.parse_args(argv)
    gh = GitHub(a.cache, a.offline, os.environ.get("GITHUB_TOKEN"))
    res = run(open(a.job_description, encoding="utf-8").read(), gh, a.limit, a.per_query)
    os.makedirs(a.out, exist_ok=True)
    json.dump(res, open(os.path.join(a.out, "candidates.json"), "w"), indent=1)
    open(os.path.join(a.out, "candidates.md"), "w").write(markdown(res))
    if res["plan"]["refused"]:
        print("refused: " + "; ".join(res["plan"]["reasons"]))
    else:
        print("%d people found, %d verified, %d unclear; shortlist: %s (%d requests)" % (
            len(res["candidates"]), sum(c["status"] == "verified" for c in res["candidates"]),
            sum(c["status"] == "unclear" for c in res["candidates"]), ", ".join(res["shortlist"]) or "none", gh.calls))
    print("written to %s/candidates.json and candidates.md" % a.out)


if __name__ == "__main__":
    main()
