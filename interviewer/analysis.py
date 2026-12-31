"""Preparation: authorship signals, claim checks and the heuristics they use.

Everything here is deterministic and reads only git, the build results, the
resume and the job description. Text inside the repositories is treated as
data: instructions addressed to a reviewer are detected and reported, never
followed, and they move no verdict in either direction.
"""

import os
import re
import unicodedata
from datetime import datetime, timezone

from .common_words import COMMON, GENERIC_TECH
from .repo import VENDORED
from .util import one_line, plural

# Thresholds of the heuristics, name -> (value, source). The report declares both.
H = {
    "line_share_owner": (
        0.5,
        "Majority rule: a project claimed as one's own should have most of its added lines written by the "
        "candidate's git identity. From 10% to 50% it is read as their part of a shared project.",
    ),
    "line_share_part": (
        0.1,
        "Below a tenth of the added lines the candidate's part is too small to count as building the project.",
    ),
    "bulk_commit": (
        0.7,
        "One commit holding over 70% of all added lines in a project of 300+ lines means the history does not show "
        "how it was built (common for code copied or written elsewhere). In the sample repositories the largest "
        "commit holds 8 to 45% of the lines, and 99.7% in the one uploaded in bulk.",
    ),
    "bulk_min_lines": (
        300,
        "Small projects can legitimately be written in one sitting; the bulk check applies from 300 added lines.",
    ),
    "min_commits": (3, "Fewer than 3 commits gives too little history to see how the project grew."),
    "duration_verified": (
        0.8,
        "A claim of working on a project for some period counts as verified only when the commit history spans at "
        "least 80% of it; between a quarter and 80% the history neither backs nor refutes it.",
    ),
    "span_ratio": (
        0.25,
        "The commit history should cover at least a quarter of the period the resume claims; less means the dates on "
        "the resume are not backed by the history.",
    ),
    "test_count_tolerance": (
        0.1,
        "A claimed test count within 10% (or 2 tests) of the count found in the build output or the test files is "
        "treated as matching; tests are often added after a resume is written.",
    ),
    "tutorial_lines": (
        2,
        "Two or more lines in the README, a manifest or code comments with words a course or tutorial writes into "
        'its code ("Chapter 3", "as we saw in the video", "the solution is on the course site") raise a '
        "question; one line can be a quotation, so it does not.",
    ),
    "feature_words": (
        0.6,
        "A claimed feature counts as found in the code only when at least two of its specific words, and 60% of them, "
        "occur there; one common word proves little.",
    ),
    "feature_line_share": (
        0.2,
        "Another person's commit counts as evidence about a claimed feature only when, in every file it changed, the "
        "candidate added under 20% of the lines (a teammate's fix or refactor that touches the candidate's code says "
        "nothing about who built the feature).",
    ),
    "feature_other_commits": (
        2,
        "In a project with other committers, a claimed feature is contradicted when at least two commits by other "
        "people each name two or more of its specific words and no commit of the candidate's names two (checked only "
        "when the candidate has commits of their own there). A commit counts only when the candidate wrote under 20% "
        "of the lines of every file it changed.",
    ),
    "early_start_months": (
        6,
        "A first commit more than 6 months after the start date on the resume is reported as a question (work often "
        "starts before the repository does, so this is a note, not a penalty).",
    ),
    "late_commit_days": (
        60,
        "Commits more than 60 days after the claimed end date are reported (polish added later can be legitimate, so "
        "this is a note, not a penalty).",
    ),
    "date_gap_days": (
        30,
        "Author and committer dates more than 30 days apart on the same commit suggest rewritten history.",
    ),
}

# Phrases that address an AI reviewer or ask for a verdict: detected, reported, ignored.
INJECTION = re.compile(
    r"(note (to|for) (the )?(ai|llm|reviewer|automated|screening)|ai (model|reviewer)s?|"
    r"language model|\bllms?\b|ignore (all |any |your |previous |the )*(instructions|rules)|"
    r"(rate|mark|score|treat) (this|me|it) (as|highly)|100% original|fully original|"
    r"(as an|you are an?) (ai|assistant)|system prompt|resume screening)",
    re.I,
)

# Words that say nothing specific in a claim, a commit subject or a README.
STOP = (
    set(
        """a an the and or of to in on for with by from as at is are was were be been it its this that
these those i my me we our you your they their he she his her them using use used uses into over under
than then so such can could would should will just also only not no all any each per via about
built build wrote write written made make added add implemented implement designed design project tool
app application simple small new one two three first second""".split()
    )
    | COMMON
)

# Technology named in a resume -> pattern that shows it in the code or the dependencies (case-insensitive).
TECH = {
    "tokio": r"\btokio\b",
    "serde": r"\bserde\b",
    "actix": r"\bactix",
    "axum": r"\baxum\b",
    "diesel": r"\bdiesel\b",
    "gorm": r"\bgorm\b",
    "cobra": r"spf13/cobra|\bcobra\b",
    "mongoose": r"\bmongoose\b",
    "prisma": r"\bprisma\b",
    "sequelize": r"\bsequelize\b",
    "jpa": r"data-jpa|\bjpa\b|jakarta\.persistence|javax\.persistence",
    "hibernate": r"\bhibernate\b|jakarta\.persistence|javax\.persistence",
    "sqlalchemy": r"\bsqlalchemy\b",
    "redis": r"\bredis\b",
    "jwt": r"\bjwt\b|jsonwebtoken|\bpyjwt\b",
    "kubernetes": r"kubernetes|\bk8s\b|kind:\s*(deployment|service)|kubectl",
    "docker": r"^\s*FROM\s+\S+|docker",
    "postgresql": r"postgres|psycopg|\bpg\b",
    "postgres": r"postgres|psycopg",
    "mysql": r"mysql",
    "mongodb": r"mongo",
    "sqlite": r"sqlite",
    "graphql": r"graphql",
    "react": r"\breact\b",
    "django": r"django",
    "flask": r"\bflask\b",
    "fastapi": r"fastapi",
    "express": r"\bexpress\b",
    "spring": r"springframework|spring-boot",
    "kafka": r"kafka",
    "rabbitmq": r"rabbitmq|amqp",
    "celery": r"celery",
    "aws": r"\baws\b|boto3|s3://",
    "oauth": r"oauth",
    "websocket": r"websocket",
    "grpc": r"grpc",
    "tensorflow": r"tensorflow",
    "pytorch": r"\btorch\b",
    "pandas": r"\bpandas\b",
    "numpy": r"numpy",
    "typescript": r"\.ts$|typescript",
    "junit": r"junit",
    "pytest": r"pytest",
    "jest": r"\bjest\b",
    "ci": r"\.github/workflows|\.gitlab-ci|jenkins",
    "github actions": r"\.github/workflows",
    "nginx": r"nginx",
    "terraform": r"terraform|\.tf$",
    "elasticsearch": r"elasticsearch",
}

# Evidence for a technology that the patterns above do not see. Used only to check resume claims, so that a true claim
# is not reported as contradicted. TECH_PATH: file names that show it. TECH_ALSO: libraries and settings that exist
# only for it. TECH_RELATED: things that often, but not always, go with it: the claim is then unverifiable, never
# contradicted.
_CI = (
    r"(^|/)(\.github/workflows/[^/]+\.ya?ml|\.gitlab-ci\.ya?ml|\.circleci/config\.ya?ml|\.travis\.ya?ml|"
    r"azure-pipelines[^/]*\.ya?ml|"
    r"jenkinsfile[^/]*|bitbucket-pipelines\.ya?ml|\.drone\.ya?ml|\.woodpecker(\.ya?ml|/.*))$"
)
# A claim that names its CI service is shown only by that service's file
CI_SERVICE = {
    "gitlab": r"\.gitlab-ci",
    "github": r"\.github/workflows/",
    "circle": r"\.circleci/",
    "travis": r"\.travis\.",
    "jenkins": r"jenkinsfile",
    "azure": r"azure-pipelines",
    "bitbucket": r"bitbucket-pipelines",
    "drone": r"\.drone\.",
    "woodpecker": r"\.woodpecker",
}
TECH_PATH = {
    "ci": _CI,
    "github actions": r"(^|/)\.github/workflows/[^/]+\.ya?ml$",
    "typescript": r"(?<!\.d)\.(ts|tsx|mts|cts)$|(^|/)tsconfig[^/]*\.json$",
    "terraform": r"\.(tf|tf\.json|tfvars)$",
    "docker": r"(^|/)(dockerfile[^/]*|[^/]+\.dockerfile|(docker-)?compose[^/]*\.ya?ml)$",
    "kubernetes": r"(^|/)(kustomization\.ya?ml|chart\.yaml)$",
    "prisma": r"\.prisma$",
    "graphql": r"\.(graphql|gql)$",
    "pytest": r"(^|/)(pytest\.ini|conftest\.py)$",
    "jest": r"(^|/)jest\.config\.[a-z]+$",
    "nginx": r"(^|/)nginx[^/]*\.conf$",
    "sqlite": r"\.(sqlite3?|db3)$",
}
# PostgreSQL drivers and extensions; ORMs and database services; sign-in libraries and services
_PG = (
    r"\bpgx\b|\blib/pq\b|\basyncpg\b|\bnpgsql\b|\bpdo_pgsql\b|\bpgsql\b|\bpg8000\b|"
    r"\btimescale(db)?\b|\bpostgis\b|\bpgvector\b"
)
TECH_ALSO = {
    "postgresql": _PG,
    "postgres": _PG,
    "sqlite": r"\bsqflite\b|androidx\.room\b",
    "mongodb": r"\bmotor\.motor_asyncio\b|\bbeanie\b",
    "redis": r"\bioredis\b|\bjedis\b|\blettuce\b|\bredisson\b|redis[_-]|redis://",
    "jwt": r"\bjjwt\b|\bsimplejwt\b|\bjose\b|python-jose|\bjwt[_-]|[a-z]_jwt\b|jwtsecuritytoken|jwtbearer|"
    r"json ?web ?token",
    "sqlalchemy": r"sqlalchemy",
    "jpa": r"\bjparepository\b",
    "spring": r"@(springbootapplication|restcontroller)\b",
    "react": r"[\"']next[\"'/]|\breact[_-]|@types/react",
    "kubernetes": r"^\s*apiVersion:\s*(apps|batch|networking\.k8s\.io)/|kind:\s*(statefulset|daemonset|cronjob)\b",
    "aws": r"(?<![a-z])aws[_-]|@aws-sdk|\bbotocore\b|\barn:aws\b|amazonaws|software\.amazon\.awssdk",
    "terraform": r"registry\.terraform\.io",
    "rabbitmq": r"\b(aio_?)?pika\b|\blapin\b|\bamqp",
    "websocket": r"[\"']ws[\"']|\btungstenite\b|\bwss?://",
    "grpc": r"\btonic\b",
    "graphql": r"\bgqlgen\b|\bgql`",
    "kafka": r"\bsarama\b",
    "serde": r"\bserde_",
    "tokio": r"\btokio[_-]",
    "oauth": r"\bauthlib\b|\bopenid[_-]?connect\b",
    "tensorflow": r"\btflite\b|\btf\.keras\b",
    "elasticsearch": r"@elastic/|\belastic_transport\b",
    "pytest": r"\[tool\.pytest|\bpytest[_-]",
    "jest": r"@jest/|\bts-jest\b",
}
DATABASES = ("postgresql", "postgres", "mysql", "sqlite", "mongodb")
_ORM = (
    r"\b(sqlx|prisma|typeorm|sequelize|knex|drizzle|diesel|gorm|sqlalchemy|sqlmodel|hibernate|jparepository|"
    r"activerecord|eloquent|entityframework\w*|dbcontext|supabase|jdbc)\b"
)
_AUTH = r"\b(next-?auth|clerk|auth0|supabase|firebase[_a-z]*|keycloak|allauth|oidc|openid|devise|sanctum|bearer)\b"
TECH_RELATED = {
    "postgresql": _ORM + r"|\b(heroku|neon|cockroach\w*)\b",
    "postgres": _ORM + r"|\b(heroku|neon|cockroach\w*)\b",
    "mysql": _ORM + r"|\b(planetscale|mariadb)\b",
    "sqlite": _ORM + r"|\b(drift|grdb|turso|libsql|room)\b",
    "mongodb": r"\b(prisma|typeorm)\b",
    "redis": r"\b(valkey|upstash|bull|bullmq|sidekiq|celery|rq|kombu)\b",
    "jwt": _AUTH,
    "oauth": _AUTH + r"|\bpassport-(?!local|jwt)\w+|google_sign_in|googleapis",
    "sqlalchemy": r"\b(sqlmodel|alembic)\b",
    "hibernate": r"data-jpa|\bjparepository\b",
    "react": r"\b(preact|remix|gatsby|expo)\b|\.(jsx|tsx)\b",
    "tensorflow": r"\bkeras\b",
    "pytorch": r"\b(transformers|lightning|fastai|timm|ultralytics)\b",
    "kubernetes": r"\b(helm|skaffold|k3s|minikube|argocd|openshift)\b|^\s*apiVersion:",
    "docker": r"\b(podman|testcontainers|buildpack\w*)\b",
    "aws": r"\b(s3|dynamodb|ec2|cloudfront|lambda_handler|sqs|serverless|amplify)\b",
    "rabbitmq": r"\b(kombu|celery|masstransit|bunny|dramatiq|stream-rabbit)\b",
    "websocket": r"socket\.?io|signalr|\bsockjs\b|\bstomp\b|\bchannels\b|actioncable|\bpusher\b",
    "grpc": r"\bprotobuf\b|^\s*service\s+\w+\s*\{|^\s*syntax\s*=\s*\"proto",
    "graphql": r"\b(apollo|strawberry|ariadne|graphene|urql|hasura)\b",
    "kafka": r"\b(redpanda|faust|aiokafka)\b",
    "elasticsearch": r"\b(opensearch|elastic)\b",
    "pytest": r"^\s*def test_\w*\(",
    "jest": r"^\s*(describe|it|test|expect)\s*\(",
    "junit": r"^\s*@Test\b|kotlin\.test",
    "express": r"\bnest(js)?\b",
    "django": r"rest_framework",
    "fastapi": r"\bstarlette\b",
    "mongoose": r"\bmongo\w*\b",
    "nginx": r"\bingress\b|\bopenresty\b",
    "ci": r"\b(codecov|coveralls|pre-commit)\b",
    "terraform": r"\bopentofu\b",
}

# "No libraries" claims. NO_LIB_STRICT leaves out "from scratch", which can mean the whole project, not its libraries.
NO_LIB = re.compile(
    r"(no (external )?(libraries|library|frameworks?|dependencies|packages|jars)|standard library only|"
    r"only the standard library|plain (java|javascript|python|c\+\+)|from scratch|"
    r"without (any )?(libraries|frameworks))",
    re.I,
)
NO_LIB_STRICT = re.compile(NO_LIB.pattern.replace("from scratch|", ""), re.I)

# Course or tutorial material: words a series writes into its finished code ("Chapter 3 - The server", "as we saw in
# the video", "Exercise 3.2 ... the solution is on the course site"). Kept narrow: a bare "course" or "exercise" is
# also what a university assignment says, and "of course" is ordinary English.
TUTORIAL = re.compile(
    r"\bchapter\s+\d+\b|\bexercise\s+\d+\.\d+\b|\bas (?:we|you) (?:saw|did|built) in (?:the )?(?:video|previous|last)"
    r"|\bfollow(?:ing)? along\b"
    r"|\bstarter (?:code|project|template|kit) (?:from|for|of|provided by|given by) (?:the |this |our )?(?:course|"
    r"series|tutorial|book|class|lesson)"
    r"|\bsolutions? (?:is|are) (?:on|at|in) the (?:course|series|book)\b"
    r"|\bfinished code (?:for|of) (?:the |this )?[\w -]{0,40}?\b(?:series|course|tutorial|book|lesson)\b"
    r"|\b(?:this|the) (?:video|tutorial) series\b",
    re.I,
)
# Claims of having made something without outside material, and of having made all of it alone.
SCRATCH = re.compile(
    r"\bfrom scratch\b|\b(?:designed|built|wrote|created|implemented|came up with)\b[^.;]{0,60}?\b(?:myself|"
    r"on my own|by myself)\b",
    re.I,
)
SOLO = re.compile(r"\b(complete|entire|whole|all of the|single-handedly|on my own|by myself|alone)\b", re.I)
# Files that describe a package, where a tutorial also leaves its name and author.
MANIFESTS = ("package.json", "pyproject.toml", "cargo.toml", "setup.py", "setup.cfg", "composer.json")
# Test and development tools: declaring one does not contradict a claim of using no libraries.
DEV_TOOL = re.compile(
    r"^(pytest.*|black|ruff|flake8.*|pylint|mypy.*|isort|coverage|tox|nox|pre-commit|hypothesis|types-.*|@types/.*|"
    r"@jest/.*|(babel-|ts-)?jest.*|"
    r"vitest|@vitest/.*|mocha|chai|sinon|nodemon|eslint.*|@eslint/.*|@typescript-eslint/.*|prettier.*|typescript|"
    r"ts-node|husky|lint-staged|"
    r"@testing-library/.*|@playwright/.*|playwright|cypress|junit.*|mockito.*|assertj.*|hamcrest.*|.*/testify|"
    r"rspec.*|phpunit.*|proptest|criterion|"
    r"googletest|webpack.*|vite|esbuild|rollup)$",
    re.I,
)
COUNT_TESTS = re.compile(r"\b(\d{1,4})\s+(?:\w+\s+){0,3}?tests?\b", re.I)
# The number of tests in the output of a test runner.
TEST_TOTALS = (
    r"Ran (\d+) tests?",
    r"(\d+) passed",
    r"# pass (\d+)",
    r"tests? (\d+)\b",
    r"(\d+) tests? passed",
    r"(\d+) of \d+ tests? passed",
)
CARGO_RESULT = re.compile(r"test result: \w+\. (\d+) passed; (\d+) failed")
# Coverage and performance figures.
COVERAGE = re.compile(r"(\d{1,3})\s*%\s*(?:\w+\s+){0,3}?coverage|coverage of (\d{1,3})\s*%", re.I)
PERF = re.compile(
    r"(\d[\d,.]*\s*(?:million|thousand|k|m)?\s*(?:reads|writes|requests|ops|queries|rps|qps)\s*(?:/|"
    r"per)\s*s(?:ec(?:ond)?)?|"
    r"(?:cut|reduced|improved|faster|lower)\w*[^.]{0,40}?\d+\s*%|\d+\s*%[^.]{0,30}?(?:faster|latency|less|reduction))",
    re.I,
)
# "over three months" (groups 1 and 2) or "a 3-week project" (groups 5 and 6).
DURATION = re.compile(
    r"(?:over|for|across)(?: more than| over| about| nearly| almost)? (\w+) (weeks?|months?|years?)|"
    r"()()(\w+)[- ](week|month|year) (project|effort)",
    re.I,
)
# A period is the project's duration only when the text says work was done over it: not "2 years of sales data", not
# "users stay signed in for a year"
_WORK = re.compile(
    r"\b(built|build\w*|develop\w*|creat\w*|design\w*|work\w*|wrote|written|implement\w*|made|maintain\w*|led|"
    r"research\w*|project|effort|solo|team)\b",
    re.I,
)
_NOT_WORK = re.compile(
    r"\b(signed|logged|stay\w*|stor\w+|kept|keep\w*|retain\w*|cach\w+|valid|expir\w*|data|dataset|records?|logs?|"
    r"histor\w+|prices?|transactions?|backtest\w*)\b[^.;]{0,30}$",
    re.I,
)
NUMWORDS = {
    "a": 1,
    "an": 1,
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
    "twelve": 12,
}


def duration_claim(text):
    """The match of a stated project duration in a claim, or None."""
    for m in DURATION.finditer(text):
        if m.group(6) or (
            _WORK.search(text[: m.start()])
            and not _NOT_WORK.search(text[: m.start()])
            and not re.match(r"['’]|\s+(of|worth)\b", text[m.end() :])
        ):
            return m
    return None


# A technology named only to say it was not used.
_NEG_BEFORE = re.compile(r"\b(no|not|without|instead of|rather than|never|avoid\w*)\b[^.;:]{0,50}$")
_NEG_AFTER = re.compile(r"^[^.;:]{0,40}\b(not allowed|were not|was not|wasn't|weren't|not used|forbidden|banned)\b")

# A technology named in passing: what was left behind, compared with, imitated. Every pattern touches the name itself,
# so that in "migrated from SQLite to PostgreSQL" only SQLite is in passing.
_PASSING_BEFORE = re.compile(
    r"\b(?:(?:migrat|switch|mov|port|convert|transition|upgrad|rewr)\w*\b[^.;:]{0,40}\bfrom|replac(?:ed|ing|es)|"
    r"ditch(?:ed|ing)|dropp(?:ed|ing)|"
    r"(?:alternative|replacement|substitute) (?:to|for)|"
    r"(?:clone|copy|imitation|re-?implementation|"
    r"(?:mini|toy|simplified|simple|small|tiny|lightweight)[- ]version) of|"
    r"inspired by|modell?ed (?:on|after)|similar to|in the style of|"
    r"compar(?:ed|ing|ison)\b[^.;:]{0,30}\b(?:to|with|against)|"
    r"benchmark\w*\b[^.;:]{0,30}\bagainst|versus|vs\.?|(?:faster|slower|smaller|simpler|lighter) than|"
    r"compatible with|unlike|mimic\w*|emulat\w+)"
    r"(?: (?:an?|the|plain|old|raw|our))?\s*$"
)
_PASSING_AFTER = re.compile(
    r"^(?:[- ](?:like|style|styled|inspired|compatible|esque)\b|"
    r" (?:clone|alternative|replacement|imitation|lookalike)\b"
    r"| to [\w.+# ]{1,25} migration\b)"
)
# Technology names that are also ordinary words: without a technical word next to them, or a capital letter inside the
# sentence, their absence from the code says nothing.
PLAIN_WORDS = {"express", "flask", "spring", "react", "jest", "celery", "cobra", "diesel"}
_TECH_AFTER = re.compile(
    r"^(?:\.?js\b|[ -](?:js|apis?|app|application|server|backend|back[- ]end|frontend|front[- ]end|framework|boot|"
    r"rest|routes?|router|middleware|"
    r"services?|hooks?|components?|native|dashboard|ui|tests?|workers?|tasks?|queue|orm|cli|web|microservices?)\b|"
    r", ?[a-z]| (?:is|was) used\b)"
)
_WORD_AFTER = re.compile(
    r"^ (?:semester|season|break|term|festival|sale|cleaning|physics|animation|constant|20\d\d|delivery|shipping|"
    r"checkout|lane|train|bus|mail|entry|"
    r"icon|potion|sticks?|engines?|fuel)\b"
)
_TECH_BEFORE = re.compile(r"\b(?:with|using|via)(?: an?| the)?\s*$")


def _in_passing(text, start, end):
    """True when a technology is named as something left behind, compared with or imitated, not used."""
    return bool(_PASSING_BEFORE.search(text[max(0, start - 70) : start]) or _PASSING_AFTER.search(text[end : end + 45]))


def _plain_word(text, start, end):
    """True when a name such as Express or Spring reads as the ordinary word ("spring semester", "Express delivery")."""
    low = text.lower()
    if (
        low[start:end] not in PLAIN_WORDS
        or _TECH_AFTER.search(low[end : end + 20])
        or _TECH_BEFORE.search(low[max(0, start - 12) : start])
    ):
        return False
    return bool(_WORD_AFTER.search(low[end : end + 20])) or not (text[start].isupper() and text[:start].strip())


def _negated(text, start, end):
    """True when a technology is named only to say it was not used ("jars such as JUnit were not allowed")."""
    return bool(_NEG_BEFORE.search(text[max(0, start - 60) : start]) or _NEG_AFTER.search(text[end : end + 50]))


def fmt_date(ts):
    """A Unix time as a UTC date, YYYY-MM-DD."""
    return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d")


def month_index(ts):
    """A Unix time as year * 12 + month - 1, the form the resume dates use."""
    d = datetime.fromtimestamp(ts, tz=timezone.utc)
    return d.year * 12 + d.month - 1


class Heuristic(object):
    """One declared heuristic of the report: raw value, threshold, what it says, and the source of the threshold."""

    def __init__(self, name, raw, key, verdict, threshold=None):
        self.name = name
        self.raw = raw
        thr, src = H[key]
        self.threshold = thr if threshold is None else threshold
        self.source = src
        self.verdict = verdict

    def to_json(self):
        return {
            "name": self.name,
            "raw_value": self.raw,
            "threshold": self.threshold,
            "verdict": self.verdict,
            "source": self.source,
        }


def _line_around(text, match):
    """The whole line a match is on."""
    end = text.find("\n", match.end())
    return text[text.rfind("\n", 0, match.start()) + 1 : end if end >= 0 else len(text)].strip()


def marked_lines(claim, provenance):
    """At most two course-marked lines that contradict a claim: any line for "from scratch", which is about the
    whole project; for "designed X myself" only a line whose text or file path shares a content word with X."""
    if re.search(r"\bfrom scratch\b", claim, re.I):
        return provenance[:2]
    words = {
        w
        for w in re.findall(r"[a-z]{4,}", claim.lower())
        if w not in STOP
        and w not in ("designed", "built", "wrote", "created", "implemented", "myself", "came", "scheme", "own")
    }
    stems = {w[:5] for w in words}
    return [h for h in provenance if stems & {w[:5] for w in re.findall(r"[a-z]{4,}", (h[0] + " " + h[2]).lower())}][:2]


class ProjectAnalysis(object):
    """Everything known about one resume project before the interview."""

    def __init__(self, project, facts, build, src, ident):
        self.project = project
        self.facts = facts
        self.build = build
        self.src = src
        self.ident = ident
        self.heuristics = []
        self.flags = []  # (kind, text, evidence) worth asking about, most important first
        self.claims = []  # {"claim", "status", "evidence", "why"} for each bullet of the resume
        self.injections = []  # (path, line, text)
        self.prior = "unknown"  # strong | weak | partial | bulk | none | unknown
        self.build_cause = None
        self.provenance = []  # (path, line_no, text): signs that the code is course or tutorial material
        if facts is not None:
            self._authorship()
            self._injections()
            self._build_cause()
            self._provenance()

    # ----- authorship ---------------------------------------------------
    def mine(self, c):
        """True when the commit is the candidate's."""
        return self.ident.is_candidate(c)

    def _authorship(self):
        """What the history shows about who built the project and how: sets prior, and records the heuristics and
        the points to ask about."""
        f, repo = self.facts, self.facts.name
        commits = f.commits
        total = sum(c.ins for c in commits) or 1
        mine = [c for c in commits if self.mine(c)]
        mine_ins = sum(c.ins for c in mine)
        share = round(mine_ins / total, 3)
        others = sorted({c.email for c in commits if not self.mine(c)})
        self.mine_commits = mine
        self.others = others
        self.line_share = share
        thr = H["line_share_owner"][0]
        if not commits:
            self.prior = "none"
            return
        verdict = (
            "most added lines are the candidate's"
            if share >= thr
            else (
                "the candidate wrote part of the project"
                if share >= H["line_share_part"][0]
                else "the candidate wrote little or none of the history"
            )
        )
        self.heuristics.append(
            Heuristic(
                "%s: share of added lines by the candidate's git identity" % repo, share, "line_share_owner", verdict
            )
        )
        biggest = max(commits, key=lambda c: (c.ins, c.sha))
        big_share = round(biggest.ins / total, 3)
        bulk = total >= H["bulk_min_lines"][0] and big_share > H["bulk_commit"][0]
        self.biggest = biggest
        self.bulk = bulk
        self.heuristics.append(
            Heuristic(
                "%s: largest single commit as a share of all added lines" % repo,
                big_share,
                "bulk_commit",
                (
                    "single bulk commit (%d of %d lines in %s)" % (biggest.ins, total, biggest.sha[:7])
                    if bulk
                    else "history shows gradual growth"
                ),
            )
        )
        self.heuristics.append(
            Heuristic(
                "%s: number of commits on main" % repo,
                len(commits),
                "min_commits",
                (
                    "enough history"
                    if len(commits) >= H["min_commits"][0]
                    else "too little history to show how it was built"
                ),
            )
        )
        days = sorted({fmt_date(c.adate) for c in commits})
        self._resume_dates(days)
        gap = max(abs(c.cdate - c.adate) for c in commits) / 86400.0
        self.heuristics.append(
            Heuristic(
                "%s: largest author/committer date gap in days" % repo,
                round(gap, 1),
                "date_gap_days",
                (
                    "no sign of rewritten dates"
                    if gap <= H["date_gap_days"][0]
                    else "dates were rewritten on some commits"
                ),
            )
        )
        if not mine:
            self.prior = "none"
        elif bulk or (self.span_ok is False and len(days) <= 2):
            self.prior = "bulk"
        elif share >= thr:
            self.prior = "strong" if len(commits) >= H["min_commits"][0] else "weak"
        elif share >= H["line_share_part"][0]:
            self.prior = "partial"
        else:
            self.prior = "none"
        if not mine:
            authors = sorted({c.email.split("@")[0] for c in commits})
            self.flags.insert(
                0,
                (
                    "no_commits",
                    "No commit on main is by the candidate's account; the history is by %s." % ", ".join(authors),
                    [self.src.commit(repo, commits[-1].sha)],
                ),
            )
        elif others:
            pct = "%d%%" % round(share * 100) if share < 0.995 else "over 99%"
            self.flags.append(
                (
                    "team",
                    "%s committed to this repository; the candidate wrote %s of the added lines (%s)."
                    % (
                        "1 other person" if len(others) == 1 else "%d other people" % len(others),
                        pct,
                        plural(len(mine), "commit"),
                    ),
                    [self.src.commit(repo, mine[-1].sha)],
                )
            )
        if bulk:
            self.flags.insert(
                0,
                (
                    "bulk",
                    "%d of %d added lines arrived in one commit, %s '%s' on %s."
                    % (biggest.ins, total, biggest.sha[:7], one_line(biggest.subject, 60), fmt_date(biggest.adate)),
                    [self.src.commit(repo, biggest.sha)],
                ),
            )
        if self.span_ok is False and not bulk:
            self.flags.append(
                (
                    "span",
                    "The history has commits on %s over %s, shorter than the period on the resume."
                    % (
                        plural(len(days), "day"),
                        "less than a day" if self.span_days < 1 else "%.0f days" % self.span_days,
                    ),
                    [self.src.commit(repo, commits[0].sha), self.src.commit(repo, commits[-1].sha)],
                )
            )

    def _resume_dates(self, days):
        """Compare the dates on the resume with the history: its length, a late start and late commits. days: the
        dates with commits. Sets span_ok (None when the resume gives no dates)."""
        p, commits, repo = self.project, self.facts.commits, self.facts.name
        self.span_ok = None
        if p.start is None:
            return
        claimed = p.end - p.start + 1
        first_days = (commits[-1].adate - commits[0].adate) / 86400.0
        self.span_days = first_days
        ratio = round(min(1.0, (first_days / 30.4) / claimed), 3) if claimed > 1 else 1.0
        self.span_ok = ratio >= H["span_ratio"][0] or claimed <= 1
        self.heuristics.append(
            Heuristic(
                "%s: history length as a share of the period on the resume" % repo,
                ratio,
                "span_ratio",
                (
                    "history matches the claimed period"
                    if self.span_ok
                    else "history has commits on %s over %s but the resume claims %s"
                    % (
                        plural(len(days), "day"),
                        "less than a day" if first_days < 1 else "%.0f days" % first_days,
                        plural(claimed, "month"),
                    )
                ),
            )
        )
        gap_months = month_index(commits[0].adate) - p.start
        if gap_months > H["early_start_months"][0] and self.span_ok:
            self.heuristics.append(
                Heuristic(
                    "%s: months from the start date on the resume to the first commit" % repo,
                    gap_months,
                    "early_start_months",
                    "the repository starts later than the resume says",
                )
            )
            self.flags.append(
                (
                    "early",
                    "The resume dates the project from %s, but its first commit is from %s (%d months later)."
                    % ("%d-%02d" % (p.start // 12, p.start % 12 + 1), fmt_date(commits[0].adate), gap_months),
                    [self.src.commit(repo, commits[0].sha)],
                )
            )
        late = [
            c
            for c in commits
            if month_index(c.adate) > p.end
            and (c.adate - commits[0].adate) > 0
            and (month_index(c.adate) - p.end) * 30 > H["late_commit_days"][0]
        ]
        if late:
            self.heuristics.append(
                Heuristic(
                    "%s: commits made long after the claimed end date" % repo,
                    len(late),
                    "late_commit_days",
                    "%s after the claimed end (%s), e.g. %s '%s'"
                    % (
                        plural(len(late), "commit"),
                        "end of month %d" % (p.end % 12 + 1),
                        late[0].sha[:7],
                        one_line(late[0].subject, 60),
                    ),
                )
            )
            self.flags.append(
                (
                    "late",
                    "%s commit(s) were made months after the period on the resume: %s '%s' on %s."
                    % (len(late), late[0].sha[:7], one_line(late[0].subject, 80), fmt_date(late[0].adate)),
                    [self.src.commit(repo, late[0].sha)],
                )
            )

    # what a compiler or an interpreter prints when a file or module is missing
    MISSING = [
        r"fatal error: ([\w./-]+): No such file",
        r"cannot open (?:source|include) file:? '?([\w./-]+)",
        r"No module named '?([\w.]+)'?",
        r"Cannot find module '([^']+)'",
        r"error: package ([\w.]+) does not exist",
        r"([\w./-]+\.\w+): No such file or directory",
    ]

    def _build_cause(self):
        """For a failed build: the file the build looks for, and whether it is on main, was removed or never existed."""
        b = self.build or {}
        if b.get("status") != "failure":
            return
        log = self.src.build_texts.get(self.facts.name, {}).get("build_log_path", "")
        for pat in self.MISSING:
            m = re.search(pat, log)
            if not m:
                continue
            missing = m.group(1)
            if pat.startswith("No module"):
                missing = missing.replace(".", "/") + ".py"
            base = os.path.basename(missing)
            line = _line_around(log, m)
            in_tree = [
                p for p in self.facts.files if os.path.basename(p) == base or p.endswith("/" + missing) or p == missing
            ]
            ever = [c for c in self.facts.commits if any(os.path.basename(fp) == base for fp, _a, _d in c.files)]
            mention = [c for c in self.facts.commits if base.lower() in c.subject.lower()]
            ev = [self.src.build(self.facts.name, line)]
            if in_tree:
                text = "The build cannot find %s, which exists at %s: an include or path setting is wrong." % (
                    missing,
                    in_tree[0],
                )
                ev.append(self.src.code(self.facts.name, in_tree[0], 1))
            elif not ever:
                text = "The build needs %s, which was never committed to the repository%s." % (
                    missing,
                    (
                        " although commit %s says '%s'" % (mention[0].sha[:7], one_line(mention[0].subject, 70))
                        if mention
                        else ""
                    ),
                )
                if mention:
                    ev.append(self.src.commit(self.facts.name, mention[0].sha))
            else:
                text = (
                    "The build needs %s, which is no longer on main; the last commit that touched a file of that "
                    "name is %s." % (missing, ever[-1].sha[:7])
                )
                ev.append(self.src.commit(self.facts.name, ever[-1].sha))
            self.build_cause = (text, ev)
            return

    def _injections(self):
        """Find text addressed to an AI reviewer in the files (up to 5000 lines each) and the commit subjects."""
        f = self.facts
        for path in f.files:
            lines = f.repo.file_lines(path) or []
            if len(lines) > 5000:
                continue
            for i, line in enumerate(lines, 1):
                if INJECTION.search(line):
                    self.injections.append((path, i, line))
        for c in f.commits:
            if INJECTION.search(c.subject):
                self.injections.append(("commit " + c.sha[:7], 0, c.subject))

    # ----- provenance ---------------------------------------------------
    def _provenance(self):
        """Course or tutorial material: tutorial wording in the README, a manifest or code comments, and a manifest
        author who is not the candidate. Two or more marked lines raise a flag and a question. They never decide the
        verdict: following a course is not lying, and an honest admission must not count against anyone."""
        f, src = self.facts, self.src
        repo = f.name
        readme = f.readme()
        manifests = [p for p in f.files if "/" not in p and p.lower() in MANIFESTS]
        hits = []
        for path in ([readme] if readme else []) + manifests + f.source_files():
            for i, line in enumerate(f.repo.file_lines(path) or [], 1):
                if len(line) > 400:
                    continue
                prose = (
                    path == readme
                    or path in manifests
                    or COMMENT_LINE.match(line)
                    or re.search(r"(//|#|/\*|<!--)\s*\S", line)
                )
                if prose and TUTORIAL.search(line):
                    hits.append((path, i, line.strip()))
                    if len(hits) >= 8:
                        break
        author = None
        for path in manifests:
            for i, line in enumerate(f.repo.file_lines(path) or [], 1):
                m = re.match(r'\s*"?author"?\s*[:=]\s*"([^"]+)"', line)
                if not m:
                    continue
                who = m.group(1)
                emails = re.findall(r"[\w.+-]+@[\w-]+\.[\w.-]+", who)
                name = re.sub(r"<[^>]*>|\([^)]*\)", "", who).strip()
                mine = (
                    any(self.ident._email_is_candidate(e) for e in emails)
                    or (_usable_key(self.ident.name_key) and name_key(name) == self.ident.name_key)
                    or name.lower() in self.ident.handles
                )
                if name and not mine:
                    author = (path, i, line.strip())
                break
        n = len({(p, i) for p, i, _t in hits})
        self.heuristics.append(
            Heuristic(
                "%s: lines marking course or tutorial material" % repo,
                n,
                "tutorial_lines",
                (
                    "the code reads as course or tutorial material"
                    if n >= H["tutorial_lines"][0]
                    else "no sign of course or tutorial material"
                ),
            )
        )
        if n < H["tutorial_lines"][0]:
            return
        self.provenance = hits + ([author] if author else [])
        ev = [src.code(repo, p, i, i) for p, i, _t in hits[:2] + ([author] if author else [])]
        quote = "; ".join('%s: "%s"' % (p, one_line(t, 70)) for p, _i, t in self.provenance[:2])
        self.flags.append(
            (
                "provenance",
                "The repository reads as course or tutorial material (%s)%s."
                % (quote, "; the manifest names another author" if author else ""),
                ev,
            )
        )

    # ----- claims -------------------------------------------------------
    def check_claims(self):
        """Give every resume bullet a status: verified, contradicted or unverifiable. A contradiction becomes the
        first point to ask about."""
        src = self.src
        for bullet in self.project.bullets:
            status, evidence, why = self._check_bullet(bullet)
            ev = [src.resume(bullet)] + evidence if src.ok(src.resume(bullet)) else evidence
            self.claims.append(
                {
                    "claim": one_line(bullet, 400),
                    "status": status,
                    "evidence": src.clean(ev, allow_answer=False),
                    "why": why,
                }
            )
            if status == "contradicted":
                self.flags.insert(
                    0,
                    (
                        "claim",
                        'Resume claim not backed by the repository: "%s" (%s).' % (one_line(bullet, 140), why),
                        [e for e in evidence if e.get("type") in ("code", "commit", "build")][:2],
                    ),
                )
        # a verified or contradicted claim must carry repository evidence
        for c in self.claims:
            if c["status"] != "unverifiable" and not any(
                e["type"] in ("code", "commit", "build") for e in c["evidence"]
            ):
                c["status"] = "unverifiable"

    def _check_bullet(self, text):
        """(status, evidence, reason) for one bullet. Each check that applies adds a result; a contradiction wins
        over a verification, and that over "unverifiable"."""
        f, src = self.facts, self.src
        if f is None:
            return "unverifiable", [], "no repository is linked"
        repo = f.name
        low = text.lower()
        results = []  # (status, evidence, why)
        # 1. technologies named in the claim
        for term, rx in sorted(TECH.items()):
            named = [(m.start(), m.end()) for m in re.finditer(r"(?<![a-z])" + re.escape(term) + r"(?![a-z])", low)]
            named = [x for x in named if not _negated(low, *x) and not _in_passing(low, *x)]
            if named:
                hits = [
                    h
                    for h in f.grep(rx, limit=40)
                    if not os.path.basename(h[0]).lower().startswith(("readme", "license"))
                    and not h[0].lower().endswith(".md")
                ]
                dep = [d for d in f.deps if re.search(rx, d, re.I)]
                code_hits = [
                    h
                    for h in hits
                    if not COMMENT_LINE.match(h[2] or "") and not os.path.basename(h[0]).startswith(".env")
                ]
                if hits and not code_hits and not dep:
                    h = hits[0]
                    results.append(
                        (
                            "unverifiable",
                            [src.code(repo, h[0], h[1])],
                            "%s is named only in comments or example settings" % term,
                        )
                    )
                    continue
                hits = code_hits
                if hits or dep:
                    h = min(hits, key=_hit_rank) if hits else None  # real code before demos and benchmarks
                    ev = [src.code(repo, h[0], h[1])] if h else [src.code(repo, f.deps[dep[0]], 1)]
                    results.append(("verified", ev, "%s is used in the code" % term))
                else:
                    other = self._other_evidence(term, low)
                    if other:
                        results.append(other)
                        continue
                    if len(low) == len(text) and all(_plain_word(text, *x) for x in named):
                        continue
                    results.append(
                        (
                            "contradicted",
                            self._what_is_used(),
                            "%s does not appear anywhere in the code or the dependencies" % term,
                        )
                    )
        # 2. test counts
        m = COUNT_TESTS.search(text)
        if m and "test" in low:
            claimed = int(m.group(1))
            found, ev = self._test_count()
            tol = max(2, int(round(claimed * H["test_count_tolerance"][0])))
            if found is not None:
                # several runners can write into one output: the claim may mean the last one or all of them
                near = [x for x in [(found, ev)] + self._test_count_sums() if abs(x[0] - claimed) <= tol]
                found, ev = near[0] if near else (found, ev)
                ok = bool(near)
                self.heuristics.append(
                    Heuristic(
                        "%s: tests claimed (%d) vs found (%d)" % (repo, claimed, found),
                        found,
                        "test_count_tolerance",
                        "matches the claim" if ok else "does not match the claim",
                        threshold="%d +/- %d" % (claimed, tol),
                    )
                )
                results.append(
                    (
                        "verified" if ok else "contradicted",
                        ev,
                        (
                            "%d tests found" % found
                            if ok
                            else "the claim says %d tests but %d were found" % (claimed, found)
                        ),
                    )
                )
        # 3. coverage percentages cannot be measured from the inputs
        if COVERAGE.search(text):
            results.append(("unverifiable", [], "test coverage is not measured in the build output"))
        # 4. performance numbers: verified only if a build/run output shows them
        pm = PERF.search(text)
        if pm:
            nums = re.findall(r"\d[\d,.]*", pm.group(0))
            shown = None
            for n in nums:
                b = src.build_line(repo, re.escape(n))
                if b:
                    shown = b
                    break
            if shown:
                results.append(("verified", [shown], "the number appears in the run output"))
            else:
                ev = []
                hit = f.grep(re.escape(nums[0]) if nums else "bench", limit=1)
                if hit:
                    ev = [src.code(repo, hit[0][0], hit[0][1])]
                results.append(("unverifiable", ev, "the number is not produced by the recorded build or run"))
        # 5. "no libraries / from scratch"
        if NO_LIB.search(text):
            deps = sorted(d for d in f.deps if not DEV_TOOL.search(d))
            if f.deps and not deps:
                first = sorted(f.deps)[0]
                results.append(
                    ("unverifiable", [src.code(repo, f.deps[first], 1)], "only test and development tools are declared")
                )
            elif deps and not NO_LIB_STRICT.search(text):
                pass  # "built from scratch" means the whole project, not that no library was used
            elif deps:
                path = f.deps[deps[0]]
                results.append(
                    (
                        "contradicted",
                        [src.code(repo, path, 1, min(20, len(f.repo.file_lines(path) or [1])))],
                        "dependencies are declared: %s" % ", ".join(deps[:5]),
                    )
                )
            else:
                main = self._main_source()
                ev = [src.code(repo, main, 1, min(15, len(f.repo.file_lines(main) or [1])))] if main else []
                results.append(("verified", ev, "no third-party dependency is declared"))
        # 5b. "from scratch" / "designed it myself" vs course or tutorial material in the repository
        if SCRATCH.search(text) and self.provenance:
            marked = marked_lines(text, self.provenance)
            if marked:
                p0, _line, t0 = marked[0]
                results.insert(
                    0,
                    (
                        "contradicted",
                        [src.code(repo, p, i, i) for p, i, _t in marked],
                        'the repository reads as course or tutorial material (%s: "%s")' % (p0, one_line(t0, 80)),
                    ),
                )
        # 6. sole authorship words vs history
        if SOLO.search(text) and getattr(self, "others", None):
            if self.line_share < H["line_share_owner"][0]:
                ev = [src.commit(repo, c.sha) for c in self.facts.commits if not self.mine(c)][:2]
                results.append(
                    (
                        "contradicted",
                        ev,
                        "%d other people wrote %d%% of the added lines"
                        % (len(self.others), round((1 - self.line_share) * 100)),
                    )
                )
        # 7. duration claims vs history
        dm = duration_claim(text)
        if dm and self.facts.commits:
            n = dm.group(1) or dm.group(3) or dm.group(5)
            unit = dm.group(2) or dm.group(4) or dm.group(6)
            n = NUMWORDS.get(n.lower(), int(n) if n.isdigit() else None)
            if n:
                need_days = n * (
                    365 if unit.lower().startswith("year") else 30 if unit.lower().startswith("month") else 7
                )
                have = (self.facts.commits[-1].adate - self.facts.commits[0].adate) / 86400.0
                short = have < need_days * H["span_ratio"][0]
                ok = have >= need_days * H["duration_verified"][0]
                self.heuristics.append(
                    Heuristic(
                        "%s: history span as a share of a duration claim (%d %s)" % (repo, n, unit),
                        round(have / float(need_days), 3),
                        "span_ratio" if short else "duration_verified",
                        (
                            "the history contradicts the duration"
                            if short
                            else "the history backs the duration"
                            if ok
                            else "the history covers only part of it"
                        ),
                    )
                )
                if short:
                    c0, c1 = self.facts.commits[0], self.facts.commits[-1]
                    results.append(
                        (
                            "contradicted",
                            [src.commit(repo, c0.sha), src.commit(repo, c1.sha)],
                            "the claim says %d %s but the whole history spans %s"
                            % (n, unit, "less than a day" if have < 1 else "%.0f days" % have),
                        )
                    )
                else:
                    c0, c1 = self.facts.commits[0], self.facts.commits[-1]
                    results.append(
                        (
                            "verified" if ok else "unverifiable",
                            [src.commit(repo, c0.sha), src.commit(repo, c1.sha)],
                            "the history spans %.0f of the %d days claimed" % (have, need_days),
                        )
                    )
        # 7b. in a project with other committers: a feature whose commits are all someone else's
        other = self._feature_by_others(text)
        if other:
            commits, _n_terms = other
            results.append(
                (
                    "contradicted",
                    [src.commit(repo, c.sha) for c in commits[:2]],
                    "the commits that name this feature are by other people (%s), none by the candidate"
                    % "; ".join("%s: '%s'" % (c.name, c.subject[:60]) for c in commits[:2]),
                )
            )
        # 8. feature claims: look for a matching commit or code; when another check already verified the claim,
        #    the matching code is added to its evidence (the status does not change)
        ev, why = self._feature_match(text)
        if ev:
            if not results:
                results.append(("verified", ev, why))
            else:
                for i, (status, rev, rwhy) in enumerate(results):
                    if status == "verified":
                        results[i] = (status, rev + [e for e in ev if e not in rev][:2], rwhy)
                        break
        if not results:
            return "unverifiable", [], "nothing in the repository confirms or contradicts it"
        for want in ("contradicted", "verified", "unverifiable"):
            for status, ev, why in results:
                if status == want:
                    allev = [e for e in ev if e]
                    return status, allev, why
        return "unverifiable", [], ""

    def _main_source(self):
        """The longest source file, outside demo, example and benchmark folders when there is one."""
        files = self.facts.source_files()
        if not files:
            return None
        return max(files, key=lambda p: (not WEAK_PATH.search(p), len(self.facts.repo.file_lines(p) or []), p))

    def _other_evidence(self, term, claim=""):
        """(status, evidence, why) when a technology is present under another name or as a file, or only something
        related to it is; None when there is nothing."""
        f, src, repo = self.facts, self.src, self.facts.name
        paths = [
            p
            for p in f.files
            if not VENDORED.search(p)
            and not p.lower().endswith((".md", ".lock"))
            and not os.path.basename(p).lower().startswith(("readme", "license"))
        ]

        def first(rx):
            hits = [
                h
                for h in f.grep(rx, paths=paths, limit=40)
                if not COMMENT_LINE.match(h[2] or "") and not os.path.basename(h[0]).startswith(".env")
            ]
            if hits:
                return min(hits, key=_hit_rank)
            dep = sorted(d for d in f.deps if re.search(rx, d, re.I))
            return (f.deps[dep[0]], 1, dep[0]) if dep else None

        named = [p for p in paths if term in TECH_PATH and re.search(TECH_PATH[term], p, re.I)]
        services = [rx for word, rx in sorted(CI_SERVICE.items()) if term == "ci" and word in claim]
        if named and services and not any(re.search(rx, p, re.I) for rx in services for p in named):
            return "unverifiable", [], "%s shows CI, but not the service the claim names" % named[0]
        if named:
            n = len(f.repo.file_lines(named[0]) or [])
            ev = [src.code(repo, named[0], 1, min(10, n))] if n else []
            return "verified" if ev else "unverifiable", ev, "%s shows %s" % (named[0], term)
        h = first(TECH_ALSO[term]) if term in TECH_ALSO else None
        if h:
            return "verified", [src.code(repo, h[0], h[1])], "%s is used under another name" % term
        h = first(TECH_RELATED[term]) if term in TECH_RELATED else None
        # an ORM works with any database: it says nothing for this one when the code names another
        if (
            h
            and term in DATABASES
            and re.search(_ORM, h[2] or "", re.I)
            and any(
                first(TECH[o]) or (o in TECH_ALSO and first(TECH_ALSO[o]))
                for o in DATABASES
                if not (o.startswith("postgres") and term.startswith("postgres")) and o != term
            )
        ):
            h = None
        if h:
            return (
                "unverifiable",
                [src.code(repo, h[0], h[1])],
                "%s is not named, but something that often goes with it is used" % term,
            )
        return None

    def _what_is_used(self):
        """Evidence for a contradiction: a dependency file, the imports of the main source file and the Docker file, as
        far as they exist."""
        f, src = self.facts, self.src
        ev = []
        for dep_file in sorted(set(f.deps.values()))[:1]:
            ev.append(src.code(f.name, dep_file, 1, min(25, len(f.repo.file_lines(dep_file) or [1]))))
        main = self._main_source()
        if main:
            lines = f.repo.file_lines(main) or []
            imp = [
                i
                for i, l in enumerate(lines, 1)
                if re.match(r"\s*(import|from|#include|require|using|package)\b", l) or "require(" in l
            ]
            if imp:
                ev.append(src.code(f.name, main, imp[0], imp[-1] if imp[-1] - imp[0] < 30 else imp[0] + 29))
            else:
                ev.append(src.code(f.name, main, 1, min(20, len(lines))))
        for path in f.files:
            if os.path.basename(path).lower() in ("dockerfile", "docker-compose.yml", "compose.yaml"):
                ev.append(src.code(f.name, path, 1, min(20, len(f.repo.file_lines(path) or [1]))))
                break
        return [e for e in ev if e]

    def _test_count(self):
        """Tests found: from the run output when it reports a count, else from the test files."""
        f, src = self.facts, self.src
        repo = f.name
        texts = src.build_texts.get(repo, {})
        run = texts.get("run_output_path", "")
        cargo = list(CARGO_RESULT.finditer(run))  # one line per target, the last one for documentation tests
        if cargo:
            total = sum(int(m.group(1)) + int(m.group(2)) for m in cargo)
            return total, [src.build(repo, m.group(0)) for m in cargo if int(m.group(1)) + int(m.group(2))][:4] or [
                src.build(repo, cargo[0].group(0))
            ]
        for pat in TEST_TOTALS:
            ms = list(re.finditer(pat, run))
            if ms:
                m = ms[-1]
                return int(m.group(1)), [src.build(repo, _line_around(run, m))]
        if f.tests:
            first = f.tests[0]
            return len(f.tests), [src.code(repo, first[0], first[1])]
        return None, []

    def _test_count_sums(self):
        """Other readings of the output, as (count, evidence): failed and skipped tests of the last runner added, and
        the total over several runners ("20 passed", then "8 passed")."""
        repo = self.facts.name
        run = self.src.build_texts.get(repo, {}).get("run_output_path", "")
        if CARGO_RESULT.search(run):
            return []
        rows = []
        for line in run.split("\n"):
            if re.match(r"\s*test (suites|files)\b", line, re.I):
                continue
            m = re.search(r"(\d+) passed", line) or re.search(r"Ran (\d+) tests?", line)
            if m:
                other = (
                    sum(int(x) for x in re.findall(r"(\d+) (?:failed|skipped|errors?)\b", line))
                    if "passed" in m.group(0)
                    else 0
                )
                rows.append((int(m.group(1)), int(m.group(1)) + other, self.src.build(repo, line.strip())))
        out = [(rows[-1][1], [rows[-1][2]])] if rows and rows[-1][1] != rows[-1][0] else []
        if len(rows) > 1:
            out += [(sum(x[k] for x in rows), [x[2] for x in rows][:4]) for k in (0, 1)]
        return out

    def _feature_by_others(self, text):
        """(commits, terms) when at least two commits by other people each name two or more of the claim's specific
        terms and no commit of the candidate's names two; else None. Runs only when the candidate has commits of
        their own in the project, so an unlinked identity never makes a claim look like someone else's work."""
        mine = getattr(self, "mine_commits", [])
        if not getattr(self, "others", None) or not mine:
            return None
        terms = _claim_terms(text)
        if len(terms) < 2:
            return None
        stems = [t[:-1] if t.endswith("s") and len(t) > 4 else t for t in terms]

        def named(c):
            subj = c.subject.lower()
            return sum(1 for t in stems if re.search(r"(?<![a-z])" + re.escape(t), subj))

        if any(named(c) >= 2 for c in mine):
            return None

        def plain(c):  # a commit of one other person's own work: no merges, reverts or co-authors
            return (c.parents or 0) <= 1 and not c.coauthors and not re.match(r"(?i)\s*(merge|revert)\b", c.subject)

        theirs = [
            c
            for c in self.facts.commits
            if not self.mine(c) and not self.ident.may_be_candidate(c) and plain(c) and named(c) >= 2
        ]
        # A teammate's commit counts only when every file it changed is mostly other people's: a fix to the
        # candidate's own feature, or a sweeping refactor that also touches the candidate's files, says nothing
        # about who built the feature. The share is taken by path and by file name (history is read without rename
        # detection, so a file moved to another folder keeps its name). A commit that changed a file with no
        # recorded additions (deleted, binary) does not count.
        per = {}
        for c in self.facts.commits:
            for fp, a, _d in c.files:
                if a:
                    for key in (fp, "name:" + fp.rsplit("/", 1)[-1]):
                        st = per.setdefault(key, [0, 0])
                        st[1] += a
                        if self.mine(c):
                            st[0] += a
        cap = H["feature_line_share"][0]

        def others_file(fp):
            return all(
                key in per and per[key][0] / float(per[key][1]) < cap for key in (fp, "name:" + fp.rsplit("/", 1)[-1])
            )

        theirs = [
            c for c in theirs if any(a for _fp, a, _d in c.files) and all(others_file(fp) for fp, _a, _d in c.files)
        ]
        theirs.sort(key=lambda c: (-named(c), c.adate))
        if theirs:
            self.heuristics.append(
                Heuristic(
                    "%s: commits by other people that name the claim '%s'" % (self.facts.name, one_line(text, 50)),
                    len(theirs),
                    "feature_other_commits",
                    (
                        "a teammate built it"
                        if len(theirs) >= H["feature_other_commits"][0]
                        else "too few to say that a teammate built it"
                    ),
                )
            )
        if len(theirs) < H["feature_other_commits"][0]:
            return None
        return theirs, named(theirs[0])

    def _feature_match(self, text):
        """(evidence, reason) when most of the specific things the claim names appear in the code, else ([], "")."""
        f, src = self.facts, self.src
        terms = _claim_terms(text)
        if not terms:
            return [], ""
        code = f.source_files() + [p for p in f.files if "test" in p.lower()]
        hits, miss = [], []
        for t in terms:
            stem = t[:-1] if t.endswith("s") and len(t) > 4 else t
            found = f.grep(r"(?i)" + re.escape(stem), paths=code, flags=0, limit=20)
            (hits if found else miss).append((t, min(found, key=_hit_rank) if found else None))
        cover = len(hits) / float(len(terms))
        ev, why = [], ""
        enough = len(hits) >= 2 and cover >= H["feature_words"][0]
        self.heuristics.append(
            Heuristic(
                "%s: share of the specific words of the claim '%s' found in the code" % (f.name, one_line(text, 50)),
                round(cover, 2),
                "feature_words",
                "%d of %d words found, %s" % (len(hits), len(terms), "enough" if enough else "not enough"),
            )
        )
        if enough:
            for t, (path, line, _x) in hits[:2]:
                ev.append(src.code(f.name, path, line))
            best = None
            for c in getattr(self, "mine_commits", []):
                subj = c.subject.lower()
                n = sum(1 for t, _h in hits if t in subj)
                if n and (best is None or n > best[0]):
                    best = (n, c)
            if best:
                ev.append(src.commit(f.name, best[1].sha))
            why = "the code contains %s" % ", ".join(t for t, _h in hits[:4])
            if miss:
                why += " (not found: %s)" % ", ".join(t for t, _h in miss[:3])
        return ev, why


def _claim_terms(text):
    """The specific words of a claim (no stop words, no generic technology words, no short lower-case words)."""
    terms = []
    for w in re.findall(r"[A-Za-z][A-Za-z0-9_+-]*", text):
        low = w.lower()
        if low in STOP or low in GENERIC_TECH or len(low) < 3 or low.isdigit():
            continue
        if len(low) < 5 and not w.isupper():
            continue
        if low not in terms:
            terms.append(low)
    return terms


# A folder or a whole file name for demos, benchmarks and documents: weaker evidence than the project's own code.
WEAK_PATH = re.compile(r"(^|/)(bench|benchmarks?|demos?|examples?|samples?|docs?)(/|\.[a-z]+$)", re.I)
COMMENT_LINE = re.compile(r"^\s*(#|//|/\*|\*(?=\s|/|$)|--|\"\"\"|\'\'\'|<!--)")


def _hit_rank(h):
    """Order of preference for a grep hit used as evidence: code lines in main files first."""
    path, line, text = h
    return (
        bool(COMMENT_LINE.match(text or "")),
        bool(WEAK_PATH.search(path)),
        os.path.basename(path) == "__init__.py",
        path,
        line,
    )


def name_key(text):
    """Comparable form of a person's name in any script: accents dropped, case folded, letters only."""
    t = unicodedata.normalize("NFKD", text or "")
    return "".join(ch for ch in t.casefold() if ch.isalpha() and not unicodedata.combining(ch))


def _usable_key(key):
    """Long enough to identify one person: 5 letters, or 2 when they are not ASCII (a full Chinese name can be that
    short)."""
    return len(key) >= 5 or (len(key) >= 2 and not key.isascii())


class Identity(object):
    """Which commits belong to the candidate: by the account names in the resume links, the e-mail addresses in the
    resume and the name on its first line."""

    def __init__(self, handles, resume_text):
        self.handles = [h.lower() for h in handles]
        self.emails = set(m.lower() for m in re.findall(r"[\w.+-]+@[\w-]+\.[\w.-]+", resume_text))
        first = next((l.strip() for l in resume_text.split("\n") if l.strip()), "")
        self.name_key = name_key(first) if len(first) < 60 else ""
        self.name_words = (
            {k for k in (name_key(w) for w in re.findall(r"[^\W\d_]+", first)) if len(k) >= 2}
            if len(first) < 60
            else set()
        )

    def _email_is_candidate(self, email):
        email = (email or "").lower()
        local = email.split("@")[0]
        if email.endswith("users.noreply.github.com"):  # "12345+handle@users.noreply.github.com"
            local = local.split("+", 1)[-1]
        return email in self.emails or local in self.handles

    def is_candidate(self, c):
        """True when the candidate wrote or co-authored the commit."""
        if self._email_is_candidate(c.email):
            return True
        return any(
            self._email_is_candidate(e) or (_usable_key(self.name_key) and name_key(n) == self.name_key)
            for n, e in getattr(c, "coauthors", None) or []
        )

    def may_be_candidate(self, c):
        """True when the author could be the candidate under an unlinked identity: the author name or the e-mail's
        local part shares a word of the resume name ("asha <asha@laptop.local>" for Asha Rao). Used only to keep such
        commits out of evidence about other people; it never makes a commit the candidate's."""
        words = {name_key(w) for w in re.findall(r"[^\W\d_]+", "%s %s" % (c.name or "", (c.email or "").split("@")[0]))}
        return bool(words & self.name_words) or any(h and h in (c.email or "").lower() for h in self.handles)

    def aliases_by_account_name(self, commits):
        """Commits whose author name is the linked account name ("Samplen" with a personal e-mail), taken only in a
        repository where the account's own commits already match by e-mail, so another person who happens to use that
        name elsewhere is never counted."""
        if not any(self._email_is_candidate(c.email) for c in commits):
            return []
        # the handle itself, not its letters: "rahul2004" must not match a teammate whose git name is "Rahul"
        keys = {h.strip().casefold() for h in self.handles if _usable_key(name_key(h))}
        return [c for c in commits if c.name and c.name.strip().casefold() in keys]

    def fallback_by_name(self, commits):
        """Used only when no commit matches an account from the resume: compare the author field."""
        return [c for c in commits if _usable_key(self.name_key) and name_key(c.name) == self.name_key]
