"""Build 23 synthetic candidates with odd inputs; every folder is valid by the harness's own checks.

  python3 tests/edge/make_edge.py OUT_DIR ANY_RESUME.pdf

Then run each one with the harness, from the starter kit folder (REPO is this repository, OUT_DIR an absolute path):

  python3 -m harness run --docker-image submission --candidate OUT_DIR/e1_single_commit --mode ai_only \\
      --script REPO/tests/edge/neutral.json

  e1-e6, e8-e10  odd files, resume, job description or commit identity (the names say which)
  e7             every commit by another person
  e11-e13        one bulk commit: e11 is marked as course material, e12 is not, e13 is for AI help with a part
  e14-e19        team projects with a claimed search feature; the claim must be contradicted only in e15
    e14          a teammate later fixes and refactors the candidate's search
    e15          only the teammate's commits name the search
    e16          the candidate's commit names the search in other words, a teammate's two later fixes name it
    e17          as e16, and the fixes also change a large file that the teammate owns
    e18          the candidate's search commits come from an unlinked laptop identity (not another person)
    e19          a teammate moves the candidate's search file to another folder and then fixes it
  e20-e22        every commit by an account that the resume does not name
  e23            one bulk commit and a resume that claims technology the code lacks

Answer scripts in this folder: neutral.json (all), admit.json (an honest course admission: e11, e12), ai_help.json (AI
help with a part: e13), someone_else.json ("someone else" in an ordinary sentence: e12), disown.json (the work is not
the candidate's: e7, e12). Only disown.json may end in Not Author (doc/eval/RESULTS.md).
"""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

if len(sys.argv) != 3:
    sys.exit(__doc__)
OUT = Path(sys.argv[1])
PDF = Path(sys.argv[2])
JD = """# Backend Engineer Intern

## Must have
- Python: writes and tests Python services
- SQL: designs tables and queries

## Nice to have
- Docker: builds container images
"""
JD_FLAT = "We want someone good who can build things and works well with others and learns quickly and ships."
RESUME = """Asha Rao
asha.rao@example.com
Education: B.Tech Computer Science, 2024-2028
Projects
- {proj}: built a Python service with SQL storage over 6 months (2025). github.com/asharao/{proj}
Skills: Python, SQL, Docker
"""
RESUME_NOLINK = """Asha Rao
asha.rao@example.com
Projects
- {proj}: built a Python service with SQL storage over 6 months (2025).
Skills: Python, SQL
"""


def git(d, *a, env=None):
    e = dict(os.environ, GIT_CONFIG_GLOBAL="/dev/null", **(env or {}))
    subprocess.run(["git", *a], cwd=d, check=True, capture_output=True, env=e)


def commit(d, msg, when, who=("Asha Rao", "asha.rao@example.com")):
    env = dict(
        GIT_AUTHOR_NAME=who[0],
        GIT_AUTHOR_EMAIL=who[1],
        GIT_COMMITTER_NAME=who[0],
        GIT_COMMITTER_EMAIL=who[1],
        GIT_AUTHOR_DATE=when,
        GIT_COMMITTER_DATE=when,
    )
    git(d, "add", "-A", env=env)
    git(d, "commit", "-q", "-m", msg, env=env)


PY = 'import sqlite3\n\ndef save(db, row):\n    """Store one row."""\n    db.execute("insert into t values (?)", (row,))\n\n\ndef test_save():\n    db = sqlite3.connect(":memory:")\n    db.execute("create table t (x)")\n    save(db, 1)\n'


def make(name, files_by_commit, jd=JD, resume=RESUME, who=None):
    """One candidate folder. A commit is (message, {path: text}) with an optional third item, its author."""
    c = OUT / name
    shutil.rmtree(c, ignore_errors=True)
    work = c / "work" / "proj"
    work.mkdir(parents=True)
    git(work, "init", "-q", "-b", "main")
    for i, (msg, files, *by) in enumerate(files_by_commit):
        for p, data in files.items():
            f = work / p
            f.parent.mkdir(parents=True, exist_ok=True)
            if data is None:  # None deletes the file (a move is a delete plus an add)
                f.unlink()
                continue
            f.write_bytes(data if isinstance(data, bytes) else data.encode())
        commit(
            work,
            msg,
            "2025-%02d-%02dT10:00:00" % (1 + i % 12, 1 + (i * 3) % 27),
            by[0] if by else (who or ("Asha Rao", "asha.rao@example.com")),
        )
    (c / "repos").mkdir()
    git(work, "bundle", "create", str((c / "repos" / "proj.bundle").resolve()), "HEAD", "main")
    shutil.rmtree(c / "work")
    (c / "job_description.md").write_text(jd)
    (c / "resume.txt").write_text(resume.format(proj="proj"))
    shutil.copy(PDF, c / "resume.pdf")
    b = c / "build_results" / "proj"
    b.mkdir(parents=True)
    (b / "build.log").write_text("ok\n")
    (b / "run_output.txt").write_text("1 passed\n")
    json.dump(
        {
            "id": name,
            "resume": {"pdf": "resume.pdf", "text": "resume.txt"},
            "job_description": "job_description.md",
            "repos": [{"name": "proj", "url": "https://gitforge.example/asharao/proj", "bundle": "repos/proj.bundle"}],
            "build_results": [
                {
                    "repo": "proj",
                    "status": "success",
                    "environment": "Docker image python:3.12",
                    "build_command": "pip install .",
                    "build_exit_code": 0,
                    "build_log": "build_results/proj/build.log",
                    "run_command": "pytest",
                    "run_exit_code": 0,
                    "run_output": "build_results/proj/run_output.txt",
                }
            ],
        },
        open(c / "candidate.json", "w"),
        indent=1,
    )


normal = [
    ("Add storage service", {"app/store.py": PY}),
    ("Fix insert when row is None", {"app/store.py": PY + "\n# none\n"}),
    ("Add schema migration", {"app/schema.sql": "create table t (x int);\n"}),
    ("Add tests", {"tests/test_store.py": PY}),
]
make("e1_single_commit", [("Initial commit", {"app/store.py": PY, "README.md": "# proj\n"})])
make(
    "e2_binary_notebook",
    [
        ("Add data", {"data/blob.bin": bytes(range(256)) * 40, "img/logo.png": b"\x89PNG\r\n\x1a\n" + bytes(500)}),
        (
            "Add notebook",
            {
                "analysis.ipynb": json.dumps(
                    {
                        "cells": [{"cell_type": "code", "source": ["import sqlite3\n"]}],
                        "nbformat": 4,
                        "nbformat_minor": 5,
                        "metadata": {},
                    }
                )
            },
        ),
    ],
)
make(
    "e3_non_utf8",
    normal[:2]
    + [
        (
            "Latin-1 file",
            {"app/legacy.py": "# caf\xe9 r\xe9sum\xe9\nx = 'na\xefve'\n".encode("latin-1") + b"\xff\xfe\x00bad\n"},
        )
    ]
    + normal[2:],
)
make(
    "e4_huge_file",
    normal[:1]
    + [("Generated table", {"app/big.py": "".join("ROW_%d = %d  # SELECT id FROM t\n" % (i, i) for i in range(50000))})]
    + normal[1:],
)
make("e5_no_repo_links", normal, resume=RESUME_NOLINK)
make("e6_flat_jd", normal, jd=JD_FLAT)
make("e7_no_own_commits", normal, who=("Someone Else", "other@example.org"))
make("e8_long_subject", [("Fix " + "very long subject words " * 21, {"app/store.py": PY})] + normal[1:])
make("e9_laptop_email", normal, who=("Asha Rao", "asha@Ashas-MacBook.local"))
make("e10_noreply_handle", normal, who=("asharao", "12345+asharao@users.noreply.github.com"))

# one bulk commit, with and without marks of a course
TUT_README = (
    "# proj\n\nFinished code for the PlainSteps tutorial series.\n\n## Exercises\n\nSolutions are on the course site.\n"
)
TUT_PY = "# Chapter 1 - The store\n" + PY + "# Chapter 2 - Tests\n"
RESUME_SCRATCH = """Asha Rao
asha.rao@example.com
Projects
- {proj}: built a Python service with SQL storage from scratch over 6 months (2025). github.com/asharao/{proj}

Skills
Python, SQL
"""
make(
    "e11_tutorial_admit",
    [
        (
            "initial commit",
            {
                "app/store.py": TUT_PY,
                "README.md": TUT_README,
                "app/schema.sql": "create table t (x int);\n" * 330,
                "tests/test_store.py": PY * 4,
            },
        )
    ],
    resume=RESUME_SCRATCH,
)
make(
    "e12_admit_unmarked",
    [
        (
            "initial commit",
            {
                "app/store.py": PY,
                "README.md": "# proj\n\nA small storage service.\n",
                "app/schema.sql": "create table t (x int);\n" * 330,
                "tests/test_store.py": PY * 4,
            },
        )
    ],
    resume=RESUME_SCRATCH,
)
make(
    "e13_ai_help",
    [
        (
            "initial commit",
            {
                "app/store.py": PY,
                "README.md": "# proj\n\nA small storage service.\n",
                "app/schema.sql": "create table t (x int);\n" * 330,
                "tests/test_store.py": PY * 4,
            },
        )
    ],
    resume=RESUME_SCRATCH,
)

# team projects: RAVI is the teammate
RAVI = ("Ravi Menon", "ravi.menon@example.com")
SEARCH = 'def search(rows, max_price=None, category=None):\n    """Filter menu rows by price and category."""\n    out = [r for r in rows if max_price is None or r["price"] <= max_price]\n    return [r for r in out if category is None or r["category"] == category]\n'
RESUME_TEAM = """Asha Rao
asha.rao@example.com

PROJECTS
{proj} - Canteen menu service | Jan 2025 - Jun 2025
https://gitforge.example/asharao/{proj}
- Built a Python service with SQL storage.
- Implemented menu search filters by price and category.

SKILLS
Languages: Python, SQL
"""
make(
    "e14_team_refactor",
    [
        ("Add storage service", {"app/store.py": PY}),
        ("Add menu search filters by price and category", {"app/search.py": SEARCH}),
        ("Add schema migration", {"app/schema.sql": "create table t (x int);\n"}),
        ("Fix search price filter rounding", {"app/search.py": SEARCH + "\n# round\n"}, RAVI),
        ("Refactor search category filter code", {"app/search.py": SEARCH + "\n# round\n# tidy\n"}, RAVI),
        ("Add tests", {"tests/test_store.py": PY}),
    ],
    resume=RESUME_TEAM,
)
make(
    "e16_team_other_words",
    [
        ("Add storage service", {"app/store.py": PY}),
        ("Implement query endpoint", {"app/search.py": SEARCH}),
        ("Add schema migration", {"app/schema.sql": "create table t (x int);\n"}),
        ("Fix search price filter rounding", {"app/search.py": SEARCH + "\n# round\n"}, RAVI),
        ("Search category filter tests", {"app/search.py": SEARCH + "\n# round\n# t\n"}, RAVI),
        ("Add tests", {"tests/test_store.py": PY}),
    ],
    resume=RESUME_TEAM,
)
ROUTER = "".join("def route_%d(req):\n    return handle(req, %d)\n\n" % (i, i) for i in range(100))
make(
    "e17_team_big_shared_file",
    [
        ("Add storage service", {"app/store.py": PY}),
        ("Implement query endpoint", {"app/search.py": SEARCH}),
        ("Add router", {"app/router.py": ROUTER}, RAVI),
        (
            "Fix search price filter in router",
            {"app/search.py": SEARCH + "\n# r\n", "app/router.py": ROUTER + "# a\n"},
            RAVI,
        ),
        (
            "Search category filter route",
            {"app/search.py": SEARCH + "\n# r\n# c\n", "app/router.py": ROUTER + "# a\n# b\n"},
            RAVI,
        ),
        ("Add tests", {"tests/test_store.py": PY}),
    ],
    resume=RESUME_TEAM,
)
LAPTOP = ("asha", "asha@laptop.local")
make(
    "e18_team_laptop_identity",
    [
        ("Add storage service", {"app/store.py": PY}),
        ("Add menu search filters by price and category", {"app/search.py": SEARCH}, LAPTOP),
        ("Add schema migration", {"app/schema.sql": "create table t (x int);\n"}),
        ("Fix search price filter rounding", {"app/search.py": SEARCH + "\n# round\n"}, LAPTOP),
        ("Search category filter tests", {"app/search.py": SEARCH + "\n# round\n# t\n"}, LAPTOP),
        ("Add tests", {"tests/test_store.py": PY}),
    ],
    resume=RESUME_TEAM,
)
make(
    "e19_team_renamed_file",
    [
        ("Add storage service", {"app/store.py": PY}),
        ("Implement query endpoint", {"app/search.py": SEARCH}),
        ("Add schema migration", {"app/schema.sql": "create table t (x int);\n"}),
        ("Move search into the menu package", {"app/menu/search.py": SEARCH, "app/search.py": None}, RAVI),
        ("Fix search price filter rounding", {"app/menu/search.py": SEARCH + "\n# round\n"}, RAVI),
        ("Search category filter tests", {"app/menu/search.py": SEARCH + "\n# round\n# t\n"}, RAVI),
        ("Add tests", {"tests/test_store.py": PY}),
    ],
    resume=RESUME_TEAM,
)
make(
    "e15_team_claims_other",
    [
        ("Add storage service", {"app/store.py": PY}),
        ("Add menu search filters by price and category", {"app/search.py": SEARCH}, RAVI),
        ("Add schema migration", {"app/schema.sql": "create table t (x int);\n"}),
        ("Fix search price filter rounding", {"app/search.py": SEARCH + "\n# round\n"}, RAVI),
        ("Add tests", {"tests/test_store.py": PY}),
    ],
    resume=RESUME_TEAM,
)

# In git these equal e7; none may be Not Author on vague answers alone (doc/eval/RESULTS.md, "Unlinked accounts and
# honest sentences")
make("e20_unset_git", normal, who=("user", "user@DESKTOP-7Q2"))
make("e21_nickname_account", normal, who=("darkcoder", "darkcoder99@mail.example"))
make("e22_root_identity", normal, who=("root", "root@localhost"))
RESUME_OVERCLAIM = RESUME_TEAM.replace(
    "- Implemented menu search filters by price and category.",
    "- Added Redis caching for the menu.\n- Stored orders in PostgreSQL.",
)
make(
    "e23_bulk_overclaim",
    [
        (
            "initial commit",
            {
                "app/store.py": PY,
                "README.md": "# proj\n\nA small storage service.\n",
                "app/schema.sql": "create table t (x int);\n" * 330,
                "tests/test_store.py": PY * 4,
            },
        )
    ],
    resume=RESUME_OVERCLAIM,
)
print("built", sorted(p.name for p in OUT.iterdir()))
