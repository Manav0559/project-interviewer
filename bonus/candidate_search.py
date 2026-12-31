"""Candidate search from a job description (optional feature; the only part of the system that uses the internet).

  python3 -m bonus.candidate_search JOB.md [--out DIR] [--cache DIR] [--people 25] [--limit 10] [--offline]

  1. Job description (jobdesc.py). Too vague: refused, with the reasons. Else: must-have and good-to-have requirements,
     each with the skills that can be checked in code, and the requirements that cannot be checked at all.
  2. Search. Public GitHub repositories that name the must-have skills; their owners (personal accounts) are the people.
  3. Verify, per person, in up to REPOS of their own repositories:
       a. authorship of the repository: not a fork, the person made most of the commits (commits without an account count
          as someone else's), over at least MIN_DAYS, not in bursts, and the first commit did not bring in most of the code;
       b. each skill: the source code uses it (skills.py), at a fixed commit, with a link to the line;
       c. authorship of that file: the person made at least half of its commits. Otherwise it is not evidence about them.
  4. Decide:
       verified   every checkable must-have is shown in code they wrote
       partial    at least half of the must-haves are
       unclear    the code fits, but authorship cannot be judged, or a request failed
       rejected   otherwise
     "verified" means shown in public code under that account. It does not say who typed it: that is what the interview
     is for. A missing skill means "not shown in the repositories read", never "does not have it".

Kept about a person: account name, repository, counts, dates and links. Never a name, e-mail address or location.
Nobody is contacted. The same cache gives the same output.
"""

import argparse
import datetime
import json
import os
import re
import sys
import urllib.parse

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from bonus import jobdesc, skills  # noqa: E402
from bonus.github import Failed, GitHub, OutOfRequests  # noqa: E402

REPOS = 3  # repositories read per person
MIN_SHARE = 0.6  # share of the repository's commits made by the person
MIN_FILE_SHARE = 0.5  # share of the evidence file's commits made by the person
MIN_COMMITS = 10
MIN_DAYS = 30  # first to last commit
MAX_PER_DAY = 15  # commits per active day: above this a bulk or generated history
MAX_FIRST = 0.7  # share of today's code size that the first commit added: above this an upload of finished code
FILE_PAGES = 5  # hundreds of commits read to judge who wrote a file
FILE_TRIES = 3  # evidence files whose authorship is checked per skill
STATUS = ("verified", "partial", "unclear", "rejected")
q = urllib.parse.quote


# ---------------------------------------------------------------- step 2: search
def queries(plan, since):
    """[(query, skills it stands for)]: every accepted must-have language with every other must-have skill."""
    langs = list(dict.fromkeys(jobdesc.languages(plan)))[:3]
    topics = list(
        dict.fromkeys(
            s
            for r in plan["must"]
            for g in r["skills"]
            for s in g
            if s not in skills.LANGS and s not in jobdesc.GENERIC
        )
    )
    if len(topics) < 2:
        topics += plan["also_named"][:2]
    if len(topics) < 2:
        topics += [
            s
            for r in plan["nice"]
            for g in r["skills"]
            for s in g
            if s not in skills.LANGS and s not in jobdesc.GENERIC and s not in topics
        ][:2]
    # repositories too young to show a history are not asked for
    before = (datetime.date.fromisoformat(since) + datetime.timedelta(days=365 - 2 * MIN_DAYS)).isoformat()
    base = "fork:false archived:false is:public size:30..40000 pushed:>%s created:<%s" % (since, before)
    out = []
    for t in topics[:4] or [None]:
        for l in langs or [None]:
            out.append(
                " ".join(
                    x
                    for x in (
                        t and '"%s" in:name,description,readme,topics' % t,
                        base,
                        l and 'language:"%s"' % l,
                        None if t else "stars:>1",
                    )
                    if x
                )
            )
    return out[:9]


def _days(item):
    """Days between creation and last push: a repository younger than MIN_DAYS is read last."""
    a, b = (datetime.date.fromisoformat(item[k][:10]) for k in ("created_at", "pushed_at"))
    return (b - a).days


def _repos(body, last):
    items = body["items"] if isinstance(body, dict) else body
    return [
        [i["owner"]["login"], i["full_name"], _days(i)]
        for i in items
        if i.get("owner")
        and i["owner"].get("login")
        and i["owner"]["type"] == "User"
        and not i["fork"]
        and not i["archived"]
    ]


def search(gh, plan, since, notes, per_query=30):
    """{login: [repository, matched by the most queries first]}, people matched by the most queries first."""
    found, age, failed, qs = {}, {}, 0, queries(plan, since)
    for text in qs:
        try:
            for login, full, days in gh.get(
                "/search/repositories?" + urllib.parse.urlencode({"q": text, "sort": "updated", "per_page": per_query}),
                "repos 2",
                _repos,
            ):
                age[full] = days
                r = found.setdefault(login, {})
                r[full] = r.get(full, 0) + 1
        except Failed as e:
            failed += 1
            notes.append("a search query failed: %s" % e)
    if qs and failed == len(qs):
        raise OutOfRequests("every search query failed")
    order = sorted(found, key=lambda l: (-max(found[l].values()), -len(found[l]), l.lower()))
    return {l: sorted(found[l], key=lambda f: (age[f] < MIN_DAYS, -found[l][f], f.lower())) for l in order}


# ---------------------------------------------------------------- step 3: verify
def _mine(login):
    """Contributors reduced to [commits of the person, commits of everyone but bots]."""

    def reduce(body, last):
        rows = [c for c in body or [] if c.get("type") != "Bot" and not str(c.get("login") or "").endswith("[bot]")]
        return [
            sum(c["contributions"] for c in rows if (c.get("login") or "").lower() == login.lower()),
            sum(c["contributions"] for c in rows),
            last,
        ]

    return reduce


def _dates(body, last):
    return {
        "days": sorted(c["commit"]["author"]["date"][:10] for c in body or []),
        "shas": [c["sha"] for c in body or []],
        "last": last,
    }


def _file_share(login):
    def reduce(body, last):
        return [
            sum(((c.get("author") or {}).get("login") or "").lower() == login.lower() for c in body or []),
            len(body or []),
            last,
        ]

    return reduce


def _added(body, last):
    return sum(
        f.get("additions", 0)
        for f in body.get("files") or []
        if skills.language_of(f["filename"]) and not skills.NOT_OWN.search(f["filename"])
    )


def authorship(gh, login, full, lines):
    """("ok" | "thin" | "no", reason)"""
    mine = total = 0
    page = 1
    while True:
        a, b, last = gh.get(
            "/repos/%s/contributors?anon=1&per_page=100&page=%d" % (full, page), "share of " + login, _mine(login)
        )
        mine, total = mine + a, total + b
        if page >= min(last, 10):
            break
        page += 1
    share = mine / float(total) if total else 0.0
    if share < MIN_SHARE:
        return "no", "made %d of %d commits (%d%%, needs %d%%)" % (mine, total, share * 100, MIN_SHARE * 100)
    path = "/repos/%s/commits?author=%s&per_page=100&page=%%d" % (full, q(login))
    new = gh.get(path % 1, "dates", _dates)
    old = gh.get(path % new["last"], "dates", _dates) if new["last"] > 1 else new
    if not new["days"] or not old["days"]:
        return "thin", "no commit is linked to the account"
    days = old["days"] + (new["days"] if old is not new else [])
    n = 100 * (new["last"] - 1) + len(old["days"])
    span = (datetime.date.fromisoformat(max(days)) - datetime.date.fromisoformat(min(days))).days
    base = "made %d of %d commits (%d%%) over %d days" % (mine, total, share * 100, span)
    if n < MIN_COMMITS or span < MIN_DAYS:
        return "thin", base + ": too short a history to judge (needs %d commits over %d days)" % (MIN_COMMITS, MIN_DAYS)
    if len(days) / float(len(set(days))) > MAX_PER_DAY:
        return "thin", base + ": more than %d commits per active day looks like a bulk history" % MAX_PER_DAY
    first = gh.get("/repos/%s/commits/%s" % (full, old["shas"][-1]), "added", _added)
    if lines and first > MAX_FIRST * lines:
        return (
            "thin",
            base
            + ": the first commit added %d lines of code and the repository has %d, so most of it arrived finished"
            % (first, lines),
        )
    return "ok", base


def _scan(files, names):
    found, lines = skills.scan(files)
    return [dict(skills.scan_names(files, names), **found), lines]


def read_repo(gh, login, full, wanted, names=()):
    """One repository: authorship, and for each wanted skill a link to code the person wrote."""
    out = {"repository": "https://github.com/" + full, "shown": {}, "others": []}
    try:
        info = gh.get("/repos/" + full, "info", lambda b, l: [b["default_branch"], b["fork"], b["owner"]["login"]])
        if info[1] or info[2].lower() != login.lower():
            return dict(out, authorship="no", reason="a fork, or owned by someone else")
        sha = gh.get("/repos/%s/commits/%s" % (full, q(info[0], safe="")), "sha", lambda b, l: b["sha"])
        found, lines = gh.source(full, sha, "scan 14 " + ",".join(names), lambda files: _scan(files, names))
        out["authorship"], out["reason"] = authorship(gh, login, full, sum(lines.values()))
        if out["authorship"] == "no":
            return out
        share = {}
        for s in sorted(wanted):
            for path, line in found.get(s, [])[:FILE_TRIES]:
                real = path[:-3] if path.endswith(".ipynb.py") else path
                if real not in share:
                    a = b = 0
                    pages = page = 1
                    while page <= min(pages, FILE_PAGES):
                        x, y, last = gh.get(
                            "/repos/%s/commits?path=%s&sha=%s&per_page=100&page=%d" % (full, q(real), sha, page),
                            "file share 2 of " + login,
                            _file_share(login),
                        )
                        a, b, page = a + x, b + y, page + 1
                        pages = max(pages, last)
                    share[real] = a, b, pages
                a, b, pages = share[real]
                if b and a >= MIN_FILE_SHARE * b:
                    link = "https://github.com/%s/blob/%s/%s" % (full, sha, q(real))
                    out["shown"][s] = {
                        "file": real,
                        "link": link + ("#L%d" % line if line and real == path else ""),
                        "by_person": "%d of %s%d commits" % (a, "the latest " if pages > FILE_PAGES else "", b),
                    }
                    break
            else:
                if found.get(s):
                    out["others"].append(s)
    except Failed as e:
        out.update(authorship="unknown", reason="not checked: %s" % e)
    return out


def decide(plan, repos):
    """Status, reasons and the evidence per requirement from the repositories read."""
    good = [r for r in repos if r["authorship"] == "ok"]
    open_ = [r for r in repos if r["authorship"] in ("thin", "unknown")]

    def cover(reqs, rs):
        rows = []
        for r in reqs:
            groups = []
            for g in r["skills"]:
                ev = next(((s, x["shown"][s]) for x in rs for s in g if s in x["shown"]), None)
                groups.append({"skills": g, "evidence": ev and dict(ev[1], skill=ev[0])})
            rows.append({"requirement": r["text"], "shown": all(g["evidence"] for g in groups), "groups": groups})
        return rows

    must, nice = cover(plan["must"], good), cover(plan["nice"], good)
    n = sum(r["shown"] for r in must)
    might = sum(r["shown"] for r in cover(plan["must"], good + open_))
    unknown = any(r["authorship"] == "unknown" for r in repos)
    if n == len(must):
        status = "verified"
    elif 2 * n >= len(must):
        status = "partial"
    elif 2 * might >= len(must) or unknown:
        status = "unclear"
        if might > n:
            must = cover(plan["must"], good + open_)
    else:
        status = "rejected"
    reasons = [
        "%d of %d must-have and %d of %d good-to-have requirements shown in code they wrote"
        % (n, len(must), sum(r["shown"] for r in nice), len(nice))
    ]
    missing = [" or ".join(g["skills"]) for r in cover(plan["must"], good) for g in r["groups"] if not g["evidence"]]
    if missing:
        reasons.append("not shown in the repositories read: " + ", ".join(dict.fromkeys(missing)))
    return {
        "status": status,
        "must_shown": n,
        "nice_shown": sum(r["shown"] for r in nice),
        "reasons": reasons,
        "must": must,
        "nice": nice,
        "also": {n: next((x["shown"][n] for x in good if n in x["shown"]), None) for n in plan["also_named"]},
    }


def _more(body, last):
    return [
        [i["full_name"], i["language"], i["size"], _days(i)] for i in body or [] if not i["fork"] and not i["archived"]
    ]


def check_person(gh, login, matched, plan):
    """Read up to REPOS repositories, the matched ones first, until every must-have is shown; then decide."""
    wanted = set(s for r in plan["must"] + plan["nice"] for g in r["skills"] for s in g)
    names = plan["also_named"]
    need = [g for r in plan["must"] for g in r["skills"]]
    repos, queue = [], list(matched)
    asked = False
    while len(repos) < REPOS:
        have = set(s for r in repos if r["authorship"] == "ok" for s in r["shown"])
        if repos and all(have & set(g) for g in need):
            break
        if not queue and not asked:  # their other recent repositories, those in a wanted language first
            asked = True
            try:
                rows = gh.get("/users/%s/repos?sort=pushed&type=owner&per_page=30" % q(login), "more 2", _more)
                langs = set(wanted) & set(skills.LANGS)
                rows = [r for r in rows if r[0] not in matched and 30 <= r[2] <= 40000]
                queue = [r[0] for r in sorted(rows, key=lambda r: (r[3] < MIN_DAYS, r[1] not in langs))]
            except Failed as e:
                repos.append(
                    {
                        "repository": "https://github.com/" + login,
                        "shown": {},
                        "others": [],
                        "authorship": "unknown",
                        "reason": "not checked: %s" % e,
                    }
                )
                break
        if not queue:
            break
        repos.append(read_repo(gh, login, queue.pop(0), wanted | set(names), names))
    return dict(
        decide(plan, repos),
        login=login,
        profile="https://github.com/" + login,
        repositories=[{k: r[k] for k in ("repository", "authorship", "reason", "others")} for r in repos],
        not_read=len(queue),
    )


def run(jd_text, gh, people=25, limit=10, today=None):
    """The whole search as plain data. When the request limit is used up it stops and keeps the people checked so far."""
    plan = jobdesc.assess(jd_text)
    res = {"plan": plan, "people": [], "shortlist": [], "found": 0, "not_checked": 0, "notes": [], "stopped": None}
    if plan["refused"]:
        return res
    kept = gh.kept(
        "search date"
    )  # the date is part of every query: keep it with the cache so a second run asks the same
    since = (
        kept["v"]
        if kept
        else gh.keep("search date", ((today or datetime.date.today()) - datetime.timedelta(days=365)).isoformat())
    )
    try:
        found = search(gh, plan, since, res["notes"])
        res["found"] = len(found)
        todo = list(found)[:people]
        res["not_checked"] = len(found)
        for login in todo:
            res["people"].append(check_person(gh, login, found[login], plan))
            res["not_checked"] -= 1
    except OutOfRequests as e:
        res["stopped"] = str(e)
    res["people"].sort(
        key=lambda p: (
            STATUS.index(p["status"]),
            -p["must_shown"],
            -p["nice_shown"],
            -sum(v is not None for v in p["also"].values()),
            p["login"].lower(),
        )
    )
    res["shortlist"] = [p["login"] for p in res["people"] if p["status"] in ("verified", "partial")][:limit]
    return res


# ---------------------------------------------------------------- step 4: report
def _line(text):
    return re.sub(r"\s+", " ", text).replace("|", "\\|").replace("<", "&lt;")


def markdown(res):
    """The result of run() as the report for a person; rejected people are counted, not named."""
    p = res["plan"]
    if p["refused"]:
        return "\n".join(
            ["# Job description refused: too vague to search with", ""]
            + ["- " + _line(r) for r in p["reasons"]]
            + [
                "",
                "Name at least two must-have skills that show in code, for example a language and a framework or database.",
                "",
            ]
        )

    def reqs(title, rows):
        return (
            ["", title, ""]
            + ["- %s (checked: %s)" % (_line(r["text"]), "; ".join(" or ".join(g) for g in r["skills"])) for r in rows]
            if rows
            else []
        )

    md = ["# Candidate search"] + reqs("Must-have:", p["must"]) + reqs("Good to have:", p["nice"])
    if p["cannot_be_checked"]:
        md += ["", "Cannot be checked in public code (ask the person):", ""] + [
            "- " + _line(t) for t in p["cannot_be_checked"]
        ]
    if p["also_named"]:
        md += [
            "",
            "Also named, checked only where code imports it, never counted against anyone: "
            + _line(", ".join(p["also_named"])),
        ]
    if res["stopped"]:
        md += ["", "**The search stopped early: %s.**" % res["stopped"]]
    count = {s: sum(x["status"] == s for x in res["people"]) for s in STATUS}
    md += [
        "",
        "%d people found, %d checked: %s. %d not checked."
        % (res["found"], len(res["people"]), ", ".join("%d %s" % (count[s], s) for s in STATUS), res["not_checked"]),
    ]
    by = {x["login"]: x for x in res["people"]}
    md += ["", "## Candidates worth reaching out to", ""] + ([] if res["shortlist"] else ["None."])
    for login in res["shortlist"]:
        x = by[login]
        md += ["### %s (%s)" % (x["profile"], x["status"]), ""] + ["- " + _line(r) for r in x["reasons"]]
        md += ["- %s: %s" % (r["repository"], _line(r["reason"])) for r in x["repositories"]]
        for kind in ("must", "nice"):
            for r in x[kind]:
                md.append("- %s: %s" % ("Must-have" if kind == "must" else "Good to have", _line(r["requirement"])))
                for g in r["groups"]:
                    e = g["evidence"]
                    md.append(
                        "  - %s: [%s](%s), %s theirs" % (e["skill"], _line(e["file"]), e["link"], e["by_person"])
                        if e
                        else "  - %s: not shown" % " or ".join(g["skills"])
                    )
        md += [
            "- Also named: %s: [%s](%s), %s theirs" % (n, _line(e["file"]), e["link"], e["by_person"])
            for n, e in x["also"].items()
            if e
        ]
        md.append("")
    md += ["## Unclear: a person should look", ""]
    rows = [x for x in res["people"] if x["status"] == "unclear"]
    md += [
        "- %s: %s" % (x["profile"], _line("; ".join(r["reason"] for r in x["repositories"] if r["authorship"] != "ok")))
        for x in rows
    ] or ["None."]
    return "\n".join(md) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("job_description")
    ap.add_argument("--people", type=int, default=25, help="people to check")
    ap.add_argument("--limit", type=int, default=10, help="people on the shortlist")
    ap.add_argument("--out", default="candidate_search_out")
    ap.add_argument("--cache", default=os.path.join(os.path.expanduser("~"), ".cache", "candidate_search"))
    ap.add_argument("--offline", action="store_true", help="answer only from the cache")
    a = ap.parse_args(argv)
    with open(a.job_description, encoding="utf-8") as f:
        jd = f.read()
    gh = GitHub(a.cache, a.offline, os.environ.get("GITHUB_TOKEN"))
    res = run(jd, gh, a.people, a.limit)
    os.makedirs(a.out, exist_ok=True)
    with open(os.path.join(a.out, "candidates.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, indent=1)
    with open(os.path.join(a.out, "candidates.md"), "w", encoding="utf-8") as f:
        f.write(markdown(res))
    if res["plan"]["refused"]:
        print("refused: " + "; ".join(res["plan"]["reasons"]))
    else:
        print(
            "%d found, %d checked, %s (%d requests)"
            % (
                res["found"],
                len(res["people"]),
                ", ".join("%d %s" % (sum(p["status"] == s for p in res["people"]), s) for s in STATUS),
                gh.calls,
            )
        )
    if res["stopped"]:
        print("stopped early: " + res["stopped"], file=sys.stderr)
    print("written to %s" % os.path.join(a.out, "candidates.md"))
    return 3 if res["stopped"] else 0


if __name__ == "__main__":
    sys.exit(main())
