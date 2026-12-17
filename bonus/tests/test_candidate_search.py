"""Offline tests of the candidate search: synthetic GitHub responses, no network."""
import json, os, shutil, sys, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
from bonus import candidate_search as cs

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


class FakeGH(cs.GitHub):
    def __init__(self, table):
        self.table, self.calls = table, 0

    def get(self, path, raw=False):
        for k in sorted(self.table, key=len, reverse=True):
            if path.startswith(k):
                return self.table[k]
        return None


def commits(n, days):
    return [{"commit": {"author": {"date": "2026-0%d-%02dT10:00:00Z" % (1 + (i * days // n) // 28, 1 + (i * days // n) % 28)}}} for i in range(n)]


def table():
    return {
        "/search/repositories": {"items": [
            {"full_name": "alice/shop-api", "owner": {"login": "alice", "type": "User"}, "fork": False, "archived": False},
            {"full_name": "bob/notes", "owner": {"login": "bob", "type": "User"}, "fork": False, "archived": False},
            {"full_name": "acme/big", "owner": {"login": "acme", "type": "Organization"}, "fork": False, "archived": False},
            {"full_name": "carol/copy", "owner": {"login": "carol", "type": "User"}, "fork": True, "archived": False}]},
        "/repos/alice/shop-api/contributors": [{"login": "alice", "contributions": 40}, {"login": "dave", "contributions": 5}],
        "/repos/alice/shop-api/commits": commits(40, 60),
        "/repos/alice/shop-api/languages": {"Python": 9000, "Dockerfile": 100},
        "/repos/alice/shop-api/git/trees": {"tree": [{"type": "blob", "path": p} for p in
                                                    ("app/main.py", "app/schema.sql", "tests/test_api.py", "Dockerfile", "requirements.txt")]},
        "/repos/alice/shop-api/contents/requirements.txt": {"encoding": "base64", "content": "ZmFzdGFwaQpwc3ljb3BnMgo="},
        "/repos/alice/shop-api": {"default_branch": "main", "fork": False},
        "/repos/bob/notes/contributors": [{"login": "bob", "contributions": 3}, {"login": "eve", "contributions": 30}],
        "/repos/bob/notes/commits": commits(3, 2),
        "/repos/bob/notes/languages": {"Python": 500},
        "/repos/bob/notes/git/trees": {"tree": [{"type": "blob", "path": "notes.py"}]},
        "/repos/bob/notes": {"default_branch": "main", "fork": False},
    }


def test_vague_job_is_refused_with_reasons():
    p = cs.assess(VAGUE)
    assert p["refused"] and any("fewer than two" in r for r in p["reasons"])
    assert any("passionate" in r for r in p["reasons"])
    assert cs.run(VAGUE, FakeGH(table()))["candidates"] == []


def test_requirements_extracted():
    p = cs.assess(JD)
    assert not p["refused"]
    assert "python" in p["must"][0]["terms"] and {"sql", "sqlite"} <= set(p["must"][1]["terms"]), p
    assert len(p["must"]) == 2 and len(p["nice"]) == 1 and "docker" in p["nice"][0]["terms"]


def test_short_language_names():
    assert "go" in cs.terms_of("Go: services in Go") and "go" not in cs.terms_of("a go-getter who will go far")
    assert "r" in cs.terms_of("Statistics in R or Python") and "c" not in cs.terms_of("Modern C++ only")


def test_search_and_verify():
    res = cs.run(JD, FakeGH(table()))
    by = {c["login"]: c for c in res["candidates"]}
    assert set(by) == {"alice", "bob"}                      # organisations and forks are not people found
    assert by["alice"]["status"] == "verified" and by["alice"]["score"] >= 4
    assert all(e["link"].startswith("https://github.com/alice/shop-api") for s in by["alice"]["shown"] for e in s["evidence"])
    assert by["bob"]["status"] == "rejected" and any("below" in r for r in by["bob"]["reasons"])
    assert res["shortlist"] == ["alice"]
    text = json.dumps(res)
    assert "@" not in text                                   # no e-mail address is ever stored


def test_burst_history_is_unclear():
    t = table()
    t["/repos/alice/shop-api/commits"] = commits(40, 1)          # 40 commits in one day
    by = {c["login"]: c for c in cs.run(JD, FakeGH(t))["candidates"]}
    assert by["alice"]["status"] == "unclear", by["alice"]["reasons"]


def test_cache_does_not_keep_errors():
    d = tempfile.mkdtemp()
    try:
        gh = cs.GitHub(d, offline=True)
        assert gh.get("/x") is None and os.listdir(d) == []
    finally:
        shutil.rmtree(d)


if __name__ == "__main__":
    for k, v in sorted(globals().items()):
        if k.startswith("test_"):
            v()
            print("ok", k)
