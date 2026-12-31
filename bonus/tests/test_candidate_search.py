"""Offline tests of the candidate search. No internet: the network is replaced below urllib, so caching, rate limits,
failures and reductions really run.

  python3 bonus/tests/test_candidate_search.py
"""

import contextlib
import datetime
import email.message
import http.client
import io
import json
import os
import re
import shutil
import sys
import tarfile
import tempfile
import urllib.error
import urllib.parse
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from bonus import candidate_search as cs, jobdesc, skills  # noqa: E402
from bonus.github import Failed, GitHub  # noqa: E402

JD = """# Backend intern
## Requirements
- Python: write and test a small service.
- SQL: queries with joins; PostgreSQL or SQLite.
## Nice to have
- Docker basics.
"""
VAGUE = """# Rockstar ninja wanted
We want a passionate self-starter and team player who can hit the ground running.
## Requirements
- Great attitude and good communication.
- Fast learner who loves technology.
"""
APP = "import sqlite3\n" + "".join("x%d = %d\n" % (i, i) for i in range(150)) + 'db.execute("SELECT a FROM t JOIN u")\n'
GOOD = {"app/main.py": APP, "Dockerfile": "FROM python:3.12\n", "README.md": "Kafka, Redis, Java\n"}
SHA = "a" * 40


class Reply(io.BytesIO):
    def __init__(self, data, headers=()):
        io.BytesIO.__init__(self, data)
        self.headers = email.message.Message()
        for k, v in dict(headers).items():
            self.headers[k] = v


class Net(object):
    """Routes: [(regex on path?query, answer)]; an answer is data, bytes, an Exception, or a function of the URL."""

    def __init__(self, routes):
        self.routes, self.urls, self.requests = list(routes), [], []

    def __call__(self, req, timeout=None):
        url = urllib.parse.unquote(req.full_url.replace("https://api.github.com", ""))
        self.urls.append(url)
        self.requests.append(req)
        for rx, a in self.routes:
            if re.search(rx, url):
                a = a(url) if callable(a) and not isinstance(a, type) else a
                if isinstance(a, Exception):
                    raise a
                if isinstance(a, Reply):
                    return Reply(a.getvalue(), dict(a.headers))
                return Reply(a if isinstance(a, bytes) else json.dumps(a).encode())
        raise http_error(404)


def http_error(code, **headers):
    h = email.message.Message()
    for k, v in headers.items():
        h[k.replace("_", "-")] = str(v)
    return urllib.error.HTTPError("u", code, "x", h, io.BytesIO(b"{}"))


def tar(files, sha=SHA):
    b = io.BytesIO()
    with tarfile.open(fileobj=b, mode="w:gz") as t:
        for p, text in files.items():
            m = tarfile.TarInfo("repo-%s/%s" % (sha[:7], p))
            m.size = len(text.encode())
            t.addfile(m, io.BytesIO(text.encode()))
    return b.getvalue()


def commit(day, login="alice"):
    return {
        "sha": SHA[:-2] + "%02d" % (day % 97),
        "author": {"login": login},
        "commit": {
            "author": {
                "name": "Alice Realname",
                "email": "alice@example.org",
                "date": str(datetime.date(2026, 1, 1) + datetime.timedelta(days=day)) + "T10:00:00Z",
            },
            "committer": {"name": "Alice Realname", "email": "alice@example.org"},
        },
    }


def repo_routes(
    login, name, files=GOOD, contributors=None, days=range(0, 80, 2), path_commits=None, first=20, fork=False
):
    r = r"/repos/%s/%s" % (login, name)
    return [
        (
            r + r"/contributors",
            contributors
            or [
                {"login": login, "type": "User", "contributions": 40},
                {"type": "Anonymous", "name": "Dave Realname", "email": "dave@example.org", "contributions": 5},
            ],
        ),
        (r + r"/commits\?path=", path_commits or [commit(3, login), commit(1, login)]),
        (r + r"/commits\?author=", [commit(d, login) for d in sorted(days, reverse=True)]),
        (r + r"/commits/main$", {"sha": SHA, "commit": commit(1)["commit"]}),
        (
            r + r"/commits/a",
            {"sha": SHA, "files": [{"filename": "app/main.py", "additions": first}], "commit": commit(1)["commit"]},
        ),
        (r + r"/tarball/", tar(files)),
        (r + "$", {"default_branch": "main", "fork": fork, "owner": {"login": login}}),
    ]


def item(full, kind="User", fork=False):
    return {
        "full_name": full,
        "owner": {"login": full.split("/")[0], "type": kind},
        "fork": fork,
        "archived": False,
        "language": "Python",
        "size": 100,
        "created_at": "2026-01-01T00:00:00Z",
        "pushed_at": "2026-04-01T00:00:00Z",
        "description": "mail me at x@example.org",
    }


def base(*people):
    out = [
        (
            r"^/search/",
            {
                "items": [item("%s/app" % p) for p in people]
                + [item("acme/big", "Organization"), item("carol/copy", fork=True)]
            },
        )
    ]
    for p in people:
        out += repo_routes(p, "app")
    return out + [(r"^/users/\w+/repos", [])]


@contextlib.contextmanager
def online(routes, **kw):
    d, old = tempfile.mkdtemp(), urllib.request.urlopen
    net = Net(routes)
    urllib.request.urlopen = net
    slept = []
    try:
        gh = GitHub(d, sleep=slept.append, **kw)
        gh.net, gh.slept = net, slept
        yield gh
    finally:
        urllib.request.urlopen = old
        shutil.rmtree(d)


def one(routes, jd=JD, **kw):
    with online(routes, **kw) as gh:
        res = cs.run(jd, gh)
        return {p["login"]: p for p in res["people"]}, res


# ---- job descriptions
def test_vague_job_is_refused_before_any_request():
    with online([]) as gh:
        res = cs.run(VAGUE, gh)
        assert res["plan"]["refused"] and not gh.net.urls
        assert any("passionate" in r for r in res["plan"]["reasons"]) and "refused" in cs.markdown(res)


def test_requirements_become_groups():
    p = jobdesc.assess(JD)
    assert not p["refused"] and [r["skills"] for r in p["must"]] == [[["Python"]], [["SQL"], ["PostgreSQL", "SQLite"]]]
    assert [r["skills"] for r in p["nice"]] == [[["Docker"]]]
    assert jobdesc.skills_in("Python or Go and Docker") == [["Python", "Go"], ["Docker"]]


def test_english_words_are_not_technologies():
    for t in (
        "a go-getter who will go far",
        "Express yourself clearly",
        "Spring 2027 intake, rest assured",
        "React swiftly to a spark of an idea",
        "Go above and beyond",
        "Java is not required",
        "no experience with PHP needed",
    ):
        assert jobdesc.skills_in(t) == [], (t, jobdesc.skills_in(t))
    assert jobdesc.skills_in("Go: services") == [["Go"]] and jobdesc.skills_in("go, postgres") == [
        ["Go"],
        ["PostgreSQL"],
    ]
    assert jobdesc.skills_in("Modern C++ only") == [["C++"]]


def test_headings_and_optional_wordings():
    p = jobdesc.assess("Required:\n- Rust and C++\n- gdb\n\nDesirable:\n- Docker\n")
    assert (
        not p["refused"]
        and [r["skills"] for r in p["must"]] == [[["Rust"], ["C++"]]]
        and [r["skills"] for r in p["nice"]] == [[["Docker"]]]
    )
    p = jobdesc.assess(
        "The role needs SQL and Python. Docker experience is useful. Airflow would be helpful but is not required."
    )
    assert len(p["must"]) == 1 and [r["skills"] for r in p["nice"]] == [[["Docker"]], [["Airflow"]]], p


def test_names_outside_the_list_make_a_description_concrete():
    p = jobdesc.assess("Required: Swift, SwiftUI, XCTest.\n\nUseful: Combine and Fastlane.\n")
    assert (
        not p["refused"]
        and [r["skills"] for r in p["must"]] == [[["Swift"]]]
        and {"SwiftUI", "XCTest"} <= set(p["also_named"])
    ), p
    assert skills.scan_names([("a.swift", "// SwiftUI\nimport SwiftUI\n")], ["SwiftUI", "XCTest"]) == {
        "SwiftUI": [("a.swift", 2)]
    }
    assert jobdesc.assess("We use AI to delight customers. MBA or BS required. Know MS Office.")["refused"]


# ---- evidence
def test_only_code_that_uses_a_skill_shows_it():
    files = [
        ("setup.py", "from setuptools import setup\n"),
        ("checkout.py", "x=1\n"),
        ("latest_news.py", "x=1\n"),
        ("assets/logo.svg", ""),
        ("static/javascript/app.py", "y=1\n"),
        ("requirements.txt", "flask\nredis\n"),
        ("README.md", "Docker Kafka"),
        ("node_modules/express/index.js", "const e = require('express')\n"),
        ("web/vendor/package.json", "{}"),
        ("a.py", "# import torch\n'import flask'\n"),
    ]
    assert skills.scan(files)[0] == {}
    found = skills.scan(
        [
            ("s.py", "import os\nfrom flask import Flask\n@app.route('/x')\n"),
            ("test_s.py", "def test_x():\n"),
            ("s.js", "const e = require('express')\n"),
            ("m.go", 'import (\n\t"github.com/jackc/pgx/v5"\n)\n'),
        ]
    )[0]
    assert "automated tests" not in skills.scan([("app/main.py", "def test_conn(req):\n")])[0]
    assert skills.scan([("a/test_x.py", "import flask\n"), ("z.py", "import flask\n")])[0]["Flask"][0][0] == "z.py"
    texts = ["x.replace(/a/, 'postgresql://***')", 'raise E("Expected postgresql://user:pass@host")']
    assert skills.scan([("a.js", t) for t in texts] + [(".tool/inbox/b.tsx", "import x from 'react'\n")])[0] == {}
    assert "PostgreSQL" in skills.scan([("ci.yml", "  DB: postgresql+psycopg://a@b/c\n")])[0]
    assert (
        skills.scan(
            [
                ("a.js", "// app.get('/x', f)\n/*\nconst e = require('express')\n*/\n"),
                ("b.py", '"""\nimport flask\n"""\n'),
                ("a.properties", "# jdbc:postgresql://localhost/x\n# u=jdbc:postgresql://h/x\n"),
            ]
        )[0]
        == {}
    )
    stub = "import org.junit.jupiter.api.Test;\nclass T {\n  @Test\n  void contextLoads() {}\n}\n"
    assert not {"automated tests", "JUnit"} & set(skills.scan([("src/test/java/ATests.java", stub)])[0])
    assert "JUnit" in skills.scan([("src/test/java/ATests.java", stub + "@Test\n void a(){}\n@Test\n void b(){}\n")])[0]
    assert (
        skills.scan(
            [
                ("db/schema.rb", "# This file is auto-generated\n" + "x = 1\n" * 200),
                ("config/routes.rb", 'get "up" => "rails/health#show", as: :h\n'),
                ("app/concerns/test_access.rb", "  def test_access_ok?\n"),
                ("Dockerfile", "# This Dockerfile is designed for production, not development.\nFROM ruby\n"),
            ]
        )[0]
        == {}
    )
    assert set(
        skills.scan([("config/routes.rb", "  resources :orders\n"), ("spec/a_spec.rb", '  it "works" do\n')])[0]
    ) == {"REST API", "automated tests"}
    assert (
        skills.scan([("q.js", "const r = await api.get('/api/x');\n")])[0] == {}
        and "REST API" in skills.scan([("q.js", "app.get('/x', f)\n")])[0]
    )
    flow = "jobs:\n  a:\n    steps:\n      - uses: actions/checkout@v4\n"
    assert (
        skills.scan(
            [
                (".github/workflows/release.yml", flow),
                (".github/workflows/c.yml", "  key: go-build\n"),
                ("x/testdata/main.tf", 'resource "aws_x" "y" {\n'),
            ]
        )[0]
        == {}
    )
    assert "CI" in skills.scan([(".github/workflows/ci.yml", flow + "      - run: npm test\n")])[0]
    assert (
        found["Flask"] == [("s.py", 2)]
        and found["REST API"] == [("s.py", 3)]
        and "automated tests" in found
        and "Express" in found
        and found["PostgreSQL"] == [("m.go", 2)]
    )


# ---- search and verification
def test_verified_person_has_links_to_fixed_commits():
    by, res = one(base("alice"))
    assert set(by) == {"alice"} and by["alice"]["status"] == "verified", by  # no organisation, no fork
    ev = by["alice"]["must"][1]["groups"][1]["evidence"]
    assert ev["link"] == "https://github.com/alice/app/blob/%s/app/main.py#L1" % SHA and ev["skill"] == "SQLite"
    assert res["shortlist"] == ["alice"] and "alice" in cs.markdown(res)


def test_nothing_personal_is_written():
    with online(base("alice")) as gh:
        out = json.dumps(cs.run(JD, gh))
        kept = [open(os.path.join(gh.cache, f)).read() for f in os.listdir(gh.cache)]
        assert len(kept) > 5
        for text in kept + [out]:
            assert "@" not in text and "email" not in text and "Realname" not in text, text


def test_unlinked_commits_count_as_someone_else():
    r = repo_routes(
        "alice",
        "app",
        contributors=[
            {"login": "alice", "type": "User", "contributions": 40},
            {"type": "Anonymous", "email": "x", "contributions": 90},
        ],
    )
    by, _ = one(r + base("alice"))
    assert by["alice"]["status"] == "rejected" and by["alice"]["repositories"][0]["authorship"] == "no"


def test_bots_do_not_count():
    r = repo_routes(
        "alice",
        "app",
        contributors=[
            {"login": "alice", "type": "User", "contributions": 40},
            {"login": "dependabot[bot]", "type": "Bot", "contributions": 900},
        ],
    )
    assert one(r + base("alice"))[0]["alice"]["status"] == "verified"


def test_evidence_in_a_file_by_someone_else_does_not_count():
    r = repo_routes("alice", "app", path_commits=[commit(1, "dave"), commit(2, "dave"), commit(3, "alice")])
    by, _ = one(r + base("alice"))
    assert by["alice"]["status"] == "rejected" and "SQLite" in by["alice"]["repositories"][0]["others"]


def test_older_commits_of_a_file_count_too():
    def path_commits(url):
        who = "alice" if url.endswith("&page=1") else "dave"
        return Reply(
            json.dumps([commit(1, who)] * 100).encode(),
            {"Link": '<https://api.github.com/x?page=3>; rel="last"'} if who == "alice" else {},
        )

    by, _ = one([(r"/commits\?path=", path_commits)] + base("alice"))
    assert by["alice"]["status"] == "rejected" and "SQLite" in by["alice"]["repositories"][0]["others"], by


def test_long_history_reads_its_first_page():
    def commits(url):
        page = int(re.search(r"page=(\d+)$", url).group(1))
        days = range(200, 170, -1) if page == 1 else range(30, 0, -1)
        return Reply(
            json.dumps([commit(d) for d in days]).encode(),
            {"Link": '<https://api.github.com/x?per_page=100&page=4>; rel="last"'},
        )

    by, _ = one([(r"/commits\?author=", commits)] + base("alice"))
    assert by["alice"]["status"] == "verified" and "over 199 days" in by["alice"]["repositories"][0]["reason"]


def test_burst_short_and_uploaded_histories_are_unclear():
    for kw in (dict(days=[1] * 40 + [60]), dict(days=range(12)), dict(first=150)):
        by, res = one(repo_routes("alice", "app", **kw) + base("alice"))
        assert by["alice"]["status"] == "unclear" and res["shortlist"] == [], (kw, by)


def test_other_repositories_can_show_the_rest():
    plain = dict(GOOD, **{"app/main.py": "".join("x%d = 1\n" % i for i in range(150))})
    r = (
        repo_routes("alice", "app", files=plain)
        + repo_routes("alice", "db", files={"q.py": APP})
        + [(r"^/users/alice/repos", [item("alice/db")])]
    )
    by, _ = one(r + base("alice"))
    assert by["alice"]["status"] == "verified" and len(by["alice"]["repositories"]) == 2
    by, _ = one(repo_routes("alice", "app", files=plain) + base("alice"))
    assert by["alice"]["status"] == "partial" and any("SQL" in x for x in by["alice"]["reasons"])


# ---- failures
def test_a_failed_request_is_never_a_rejection():
    for bad in (
        http_error(502),
        http_error(403, X_RateLimit_Remaining=4000, X_RateLimit_Reset=9e9),
        http.client.IncompleteRead(b""),
        b"",
        b"{",
        b"<html>",
    ):
        by, res = one([(r"/alice/app/(tarball|contributors)", bad)] + base("alice", "bob"))
        assert by["alice"]["status"] == "unclear" and "not checked" in by["alice"]["repositories"][0]["reason"], (
            bad,
            by["alice"],
        )
        assert by["bob"]["status"] == "verified" and not res["stopped"]


def test_failures_are_not_cached():
    with online([(r"/x", http_error(502))]) as gh:
        try:
            gh.get("/x", "t", lambda b, l: b)
            assert False
        except Failed:
            assert os.listdir(gh.cache) == [] and len(gh.net.urls) == 3


def test_bad_token_stops_with_an_error():
    _, res = one([(r".", http_error(401))])
    assert "401" in res["stopped"] and "stopped early" in cs.markdown(res)


def test_limit_used_up_keeps_what_was_checked():
    def last(url):
        return Reply(tar(GOOD), {"X-RateLimit-Remaining": "0", "X-RateLimit-Reset": "99999999999"})

    with online([(r"/bob/app/tarball", last)] + base("alice", "bob")) as gh:
        res = cs.run(JD, gh)
        assert (
            [p["login"] for p in res["people"]] == ["alice"]
            and res["not_checked"] == 1
            and "GITHUB_TOKEN" in res["stopped"]
        )
        assert gh.kept("bob/app@%s | scan 14 " % SHA)  # the last answer was kept before stopping


def test_short_waits_are_waited():
    n = []

    def once(url):
        n.append(1)
        return http_error(429, Retry_After=7) if len(n) == 1 else {"ok": 1}

    with online([(r"/x", once)], now=lambda: 1000.0) as gh:
        assert gh.get("/x", "t", lambda b, l: b) == {"ok": 1} and gh.slept == [7.0]


def test_a_cut_off_answer_is_asked_again():
    n = []

    def once(url):
        n.append(1)
        return Reply(b'{"ok"' if len(n) == 1 else b'{"ok": 1}', {"Content-Length": "9"})

    with online([(r"/x", once)]) as gh:
        assert gh.get("/x", "t", lambda b, l: b) == {"ok": 1} and len(n) == 2


# ---- cache
def test_second_run_makes_no_request_even_on_another_day():
    with online(base("alice")) as gh:
        a = cs.run(JD, gh, today=datetime.date(2026, 12, 1))
        n = len(gh.net.urls)
        b = cs.run(JD, GitHub(gh.cache, offline=True), today=datetime.date(2026, 12, 3))
        assert a == json.loads(json.dumps(b)) or json.dumps(a) == json.dumps(b)
        assert len(gh.net.urls) == n


def test_broken_and_old_cache_files():
    with online([(r"/x", {"v": 1})]) as gh:
        for bad in ('{"v": ', '{"other": 1}', "[]"):
            open(gh._file("/x | t"), "w").write(bad)
            assert gh.kept("/x | t") is None
        assert gh.get("/x", "t", lambda b, l: b) == {"v": 1}
        os.utime(gh._file("/x | t"), (1, 1))
        GitHub(gh.cache)
        assert os.listdir(gh.cache) == []


def test_token_is_not_sent_to_a_redirect_target():
    with online([(r"/x", {})], token="secret") as gh:
        gh.get("/x", "t", lambda b, l: b)
        assert (
            "Authorization" in gh.net.requests[0].unredirected_hdrs
            and "Authorization" not in gh.net.requests[0].headers
        )


# ---- report
def test_report_names_only_people_worth_a_look():
    r = repo_routes(
        "bob",
        "app",
        contributors=[
            {"login": "bob", "type": "User", "contributions": 1},
            {"login": "eve", "type": "User", "contributions": 30},
        ],
    )
    by, res = one(r + base("alice", "bob"))
    md = cs.markdown(res)
    assert by["bob"]["status"] == "rejected" and "bob" not in md and "1 rejected" in md


def test_every_accepted_language_is_searched():
    qs = cs.queries(
        jobdesc.assess("## Requirements\n- TypeScript or Go\n- Redis\n## Nice to have\n- Java\n"), "2026-01-01"
    )
    assert any('"Go"' in x for x in qs) and any('"TypeScript"' in x for x in qs) and not any("Java" in x for x in qs)


def test_probe_routes_and_addresses_for_tests_are_not_evidence():
    go = 'package x\nfunc r() {\n mux.HandleFunc("/healthz", h)\n mux.HandleFunc("GET /metrics", m)\n r.Get("/", root)\n mux.HandleFunc("/ws", w)\n}\n'
    assert (
        "REST API"
        not in skills.scan(
            [
                ("server/routes.go", go),
                ("internal/e2etestserver/main.go", 'mux.HandleFunc("/api/items", h)\n'),
                ("api/x_test.go", 'mux.HandleFunc("POST /orders", h)\n'),
            ]
        )[0]
    )
    assert skills.scan([("api/orders.go", go + 'mux.HandleFunc("POST /api/orders", create)\n')])[0]["REST API"] == [
        ("api/orders.go", 8)
    ]
    assert (
        "PostgreSQL"
        not in skills.scan(
            [
                (".github/workflows/ci.yml", "env:\n  DSN: postgres://u:p@localhost:5432/db\n"),
                ("envx/key_test.go", 'var s = "postgres://u:p@db:5432/app"\n'),
            ]
        )[0]
    )
    assert "PostgreSQL" in skills.scan([("config/app.yml", "db: postgres://u:p@db:5432/app\n")])[0]
    assert (
        {}
        == skills.scan(
            [
                ("internal/allocator/server.go", 'api.HandleFunc("GET /{$}", a.page)\n'),
                ("server/transport/websocket/router.go", 'router.Handle("/api/v1/screen/{id}", h)\n'),
                ("src/SetupPage.tsx", '  placeholder="postgres://app:secret@localhost/app"\n'),
            ]
        )[0]
    )
    assert (
        "REST API"
        in skills.scan(
            [("latest/api.go", 'mux.HandleFunc("POST /api/orders", h) // websocket clients use this too\n')]
        )[0]
    )
    assert (
        "PostgreSQL"
        in skills.scan([("contest/db.go", 'url := "postgres://u:p@db:5432/app" // placeholder = none\n')])[0]
    )
    assert (
        "REST API"
        not in skills.scan(
            [
                ("api/routes.go", 'mux.HandleFunc("/api/ws/stream", h)\n'),
                ("integration_test/s.go", 'mux.HandleFunc("/api/x", h)\n'),
            ]
        )[0]
    )
    rs = 'fn app() -> Router {\n    Router::new().route("/orders", post(create))\n}\n#[cfg(test)]\nmod tests {\n    const U: &str = "postgres://u:p@h/d";\n}\n'
    found = skills.scan([("src/api.rs", rs)])[0]
    assert found.get("REST API") == [("src/api.rs", 2)] and "PostgreSQL" not in found
    assert (
        {}
        == skills.scan(
            [
                ("benches/overhead.rs", 'Router::new().route("/orders", get(h))\n'),
                ("src/hi.rs", 'Router::new().route("/hello", get(h))\n'),
            ]
        )[0]
    )
    assert "PostgreSQL" not in skills.scan([("bridge/src/sql/tests.rs", 'redacted("postgres://u:p@db:5432/x")\n')])[0]
    assert (
        "Remote"
        not in jobdesc.assess(
            "Backend Engineer (Rust), Remote\n\nYou will write Rust services with PostgreSQL and Redis.\n"
        )["also_named"]
    )


if __name__ == "__main__":
    n = 0
    for k, v in sorted(globals().items()):
        if k.startswith("test_"):
            v()
            n += 1
            print("ok", k)
    print(n, "tests passed")
