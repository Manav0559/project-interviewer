"""What each skill looks like in a job description and in source code.

A skill is shown by the code that uses it (an import, a Dockerfile, a workflow, a query), never by a file name that
happens to contain the word, by a README, or by a dependency that is only declared.
"""

import re


def _lib(py=None, js=None, go=None, java=None, rs=None, rb=None, php=None, cs=None):
    """Patterns for the lines that load a library, per file extension."""
    out = []
    if py:
        out.append(((".py",), r"^\s*(?:from|import)\s+(?:%s)(?![\w-])" % py))
    if js:
        out.append(
            (
                (".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".vue", ".svelte"),
                r"""(?:\bfrom\s+|\brequire\(\s*|^\s*import\s+|\bimport\(\s*)['"](?:%s)(?:/[^'"]*)?['"]""" % js,
            )
        )
    if go:
        out.append(((".go",), r"""^\s*(?:import\s+)?(?:[\w.]+\s+)?"(?:%s)(?:/[^"]*)?"\s*(?://.*)?$""" % go))
    if java:
        out.append(((".java", ".kt", ".kts", ".scala"), r"^\s*import\s+(?:static\s+)?(?:%s)\b" % java))
    if rs:
        out.append(((".rs",), r"^\s*(?:pub\s+)?use\s+(?:%s)\b|^\s*#\[(?:%s)::" % (rs, rs)))
    if rb:
        out.append(((".rb",), r"""^\s*require\s+['"](?:%s)""" % rb))
    if php:
        out.append(((".php",), r"^\s*use\s+(?:%s)\\" % php))
    if cs:
        out.append(((".cs",), r"^\s*using\s+(?:%s)\b" % cs))
    return out


_CODE = (
    ".py",
    ".js",
    ".jsx",
    ".ts",
    ".tsx",
    ".mjs",
    ".cjs",
    ".go",
    ".java",
    ".kt",
    ".scala",
    ".rs",
    ".rb",
    ".php",
    ".cs",
    ".c",
    ".cc",
    ".cpp",
    ".cxx",
    ".h",
    ".hpp",
    ".swift",
    ".dart",
    ".ex",
    ".exs",
    ".r",
    ".jl",
)
_SQL_LINE = (_CODE, r"""["'`(]\s*(?:SELECT\s.+\sFROM\s|INSERT\s+INTO\s+\w|UPDATE\s+\w+\s+SET\s|CREATE\s+TABLE\s)""")
_SQL_FILE = ((".sql",), r"(?i)^\s*(?:SELECT|INSERT\s+INTO|CREATE\s+(?:TABLE|VIEW|INDEX)|UPDATE|WITH)\b")

# language -> extensions; shown by at least MIN_LINES lines of code in that language
LANGS = {
    "Python": (".py",),
    "Java": (".java",),
    "JavaScript": (".js", ".jsx", ".mjs", ".cjs"),
    "TypeScript": (".ts", ".tsx"),
    "Go": (".go",),
    "Rust": (".rs",),
    "C++": (".cpp", ".cc", ".cxx", ".hpp"),
    "C": (".c",),
    "C#": (".cs",),
    "Kotlin": (".kt",),
    "Swift": (".swift",),
    "Ruby": (".rb",),
    "PHP": (".php",),
    "Scala": (".scala",),
    "Dart": (".dart",),
    "R": (".r",),
    "Shell": (".sh", ".bash"),
    "Elixir": (".ex", ".exs"),
    "Haskell": (".hs",),
    "Julia": (".jl",),
}

# a connection address is a value (after a quote, "=" or ": "), not a word in a message
_URL = r"""(?:["'`=]|:\s)\s*"""

# skill -> (how a job description writes it, [(path regex or None, extensions or None, line regex or None)])
_S = {}


def _skill(name, words, code=(), paths=()):
    rules = [(None, tuple(e), re.compile(rx)) for e, rx in code]
    rules += [(re.compile(p, re.I), None, re.compile(rx) if rx else None) for p, rx in paths]
    _S[name] = (words, rules)


_skill("SQL", r"sql", [_SQL_FILE, _SQL_LINE])
_skill(
    "PostgreSQL",
    r"postgres(?:ql)?",
    _lib(
        py="psycopg2?|asyncpg",
        js="pg|postgres",
        go=r"github\.com/lib/pq|github\.com/jackc/pgx",
        java=r"org\.postgresql",
        rs="tokio_postgres|postgres",
    )
    + [
        (
            _CODE + (".yml", ".yaml", ".env", ".toml", ".properties"),
            _URL + r"(?:postgres(?:ql)?(?:\+\w+)?|jdbc:postgresql)://[\w${<%\[]",
        ),
        ((".prisma",), r"""provider\s*=\s*"postgresql\""""),
        ((".yml",), r"^\s*adapter:\s*postgresql\b"),
    ],
)
_skill(
    "MySQL",
    r"mysql|mariadb",
    _lib(
        py=r"pymysql|MySQLdb|mysql\.connector", js="mysql2?", go=r"github\.com/go-sql-driver/mysql", java=r"com\.mysql"
    )
    + [(_CODE + (".yml", ".yaml", ".properties"), _URL + r"(?:mysql(?:\+\w+)?|jdbc:mysql)://[\w${<%\[]")],
)
_skill(
    "SQLite",
    r"sqlite3?",
    _lib(
        py="sqlite3|aiosqlite",
        js="sqlite3?|better-sqlite3",
        go=r"github\.com/mattn/go-sqlite3|modernc\.org/sqlite",
        rs="rusqlite",
    )
    + [(_CODE, _URL + r"(?:sqlite(?:\+\w+)?:///|jdbc:sqlite:)")],
)
_skill(
    "MongoDB",
    r"mongo(?:db)?",
    _lib(
        py="pymongo|motor|mongoengine",
        js="mongodb|mongoose",
        go=r"go\.mongodb\.org/mongo-driver",
        java=r"com\.mongodb|org\.springframework\.data\.mongodb",
        rs="mongodb",
    ),
)
_skill(
    "Redis",
    r"redis",
    _lib(
        py="redis|aioredis",
        js="redis|ioredis",
        go=r"github\.com/(?:go-redis|redis|gomodule)/\w+",
        java=r"redis\.clients|io\.lettuce|org\.springframework\.data\.redis",
        rs="redis",
    ),
)
_skill(
    "Kafka",
    r"kafka",
    _lib(
        py="kafka|confluent_kafka|aiokafka",
        js="kafkajs",
        go=r"github\.com/(?:segmentio/kafka-go|IBM/sarama|Shopify/sarama|confluentinc/confluent-kafka-go)",
        java=r"org\.apache\.kafka|org\.springframework\.kafka",
        rs="rdkafka",
    ),
)
_skill(
    "RabbitMQ",
    r"rabbitmq|amqp",
    _lib(
        py="pika|aio_pika",
        js="amqplib",
        go=r"github\.com/(?:rabbitmq|streadway)/\S+",
        java=r"com\.rabbitmq|org\.springframework\.amqp",
        rs="lapin",
    ),
)
_skill("Flask", r"flask", _lib(py="flask"))
_skill("FastAPI", r"fastapi", _lib(py="fastapi"))
_skill("Django", r"django", _lib(py="django|rest_framework"))
_skill("Express", r"express(?:\.?js)?", _lib(js="express"))
_skill(
    "Node.js",
    r"node(?:\.?js)?",
    _lib(
        js=r"express|koa|fastify|@nestjs/core|(?:node:)?(?:fs|http|https|net|child_process|worker_threads|cluster|stream)(?:/promises)?"
    ),
)
_skill("NestJS", r"nest\.?js", _lib(js="@nestjs/(?:core|common)"))
_skill("React", r"react(?:\.?js)?", _lib(js="react"))
_skill("React Native", r"react[ -]native", _lib(js="react-native|expo"))
_skill("Next.js", r"next\.?js", _lib(js="next"))
_skill("Vue", r"vue(?:\.?js)?", _lib(js="vue"))
_skill("Angular", r"angular", _lib(js="@angular/core"))
_skill("Svelte", r"svelte(?:kit)?", _lib(js="svelte"), [(r"\.svelte$", None)])
_skill("Spring", r"spring(?: ?boot)?", _lib(java=r"org\.springframework"))
_skill("Hibernate", r"hibernate|jpa", _lib(java=r"org\.hibernate|(?:javax|jakarta)\.persistence"))
_skill(
    "Rails",
    r"rails|ruby on rails",
    [((".rb",), r"<\s*(?:ApplicationController|ApplicationRecord|ActiveRecord::Base|ActionController::\w+)")],
)
_skill("Laravel", r"laravel", _lib(php="Illuminate"))
_skill(
    ".NET",
    r"(?:asp)?\.net(?: core)?",
    _lib(cs=r"Microsoft\.AspNetCore|Microsoft\.EntityFrameworkCore|Microsoft\.Extensions"),
)
_skill("Gin", r"gin(?:-gonic)?", _lib(go=r"github\.com/gin-gonic/gin"))
_skill(
    "gRPC",
    r"grpc",
    _lib(py="grpc", js="@grpc/grpc-js|grpc", go=r"google\.golang\.org/grpc", java=r"io\.grpc", rs="tonic"),
)
_skill(
    "GraphQL",
    r"graphql",
    _lib(
        py="graphene|strawberry|ariadne",
        js="graphql|@apollo/(?:server|client)|apollo-server(?:-express)?",
        go=r"github\.com/(?:99designs/gqlgen|graphql-go/graphql)",
        rs="async_graphql|juniper",
    ),
)
_REST = [
    ((".py",), r"""^\s*@\w+(?:\.\w+)*\.(?:route|get|post|put|patch|delete)\(\s*(?:path\s*=\s*)?['"]/"""),
    (
        (".js", ".ts", ".mjs", ".cjs"),
        r"""\b\w*(?:app|router|server|fastify)\w*\.(?:get|post|put|patch|delete)\(\s*['"`]/""",
    ),
    ((".js", ".ts"), r"^\s*@(?:Get|Post|Put|Patch|Delete)\("),
    ((".java", ".kt"), r"@(?:RestController|(?:Get|Post|Put|Patch|Delete|Request)Mapping)\b"),
    ((".go",), r"""\.(?:HandleFunc|Handle|GET|POST|PUT|PATCH|DELETE|Get|Post|Put|Patch|Delete)\(\s*"(?:[A-Z]+ )?/"""),
    ((".rs",), r"""\.route\(\s*"/|^\s*#\[(?:get|post|put|patch|delete)\(\s*"/"""),
    ((".cs",), r"\[(?:ApiController|Http(?:Get|Post|Put|Patch|Delete))\b|\.Map(?:Get|Post|Put|Patch|Delete)\("),
    ((".php",), r"""\bRoute::(?:get|post|put|patch|delete|apiResource)\("""),
    ((".py",), r"^\s*(?:from|import)\s+rest_framework\b"),
    (
        (".rb",),
        r"""^\s*(?:resources?\s+:\w+|(?:get|post|put|patch|delete)\s+['"]/?\w[^'"]*['"]\s*(?:,|=>|do\b)(?!.*rails/health))""",
    ),
]
_skill("REST API", r"rest(?:ful)?(?: apis?)?|web services?|http apis?|web apis?|backend apis?", _REST)
_TEST = [
    ((".py",), r"^\s*(?:async\s+)?def\s+test_\w+\s*\("),
    ((".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs"), r"""^\s*(?:it|test)(?:\.each\(.*\))?\(\s*['"`]"""),
    ((".java", ".kt", ".scala"), r"^\s*@(?:Test|ParameterizedTest)\b"),
    ((".go",), r"^func\s+(?:Test|Fuzz)\w*\(\w+\s+\*testing\.[TF]\)"),
    ((".rs",), r"^\s*#\[(?:\w+::)?test\b"),
    ((".rb",), r"""^\s*it\s+['"]|^\s*def\s+test_"""),
    ((".cs",), r"^\s*\[(?:Fact|Theory|Test|TestMethod)\b"),
    ((".cpp", ".cc", ".cxx"), r"^\s*(?:TEST(?:_F|_P|_CASE)?)\s*\("),
    ((".php",), r"^\s*public\s+function\s+test\w+\("),
    ((".swift",), r"^\s*func\s+test\w+\("),
    ((".dart",), r"""^\s*(?:test|testWidgets)\(\s*['"]"""),
]
_skill(
    "automated tests",
    r"(?:unit|integration|automated|end-to-end|e2e)[ -]tests?|(?:unit|integration|automated) testing|testing|tests",
    _TEST,
)
_skill("pytest", r"pytest", _lib(py="pytest"))
_skill("JUnit", r"junit", _lib(java=r"org\.junit"))
_skill("Jest", r"jest", _lib(js="@jest/globals"), [(r"(^|/)jest\.config\.\w+$", None)])
_skill("Playwright", r"playwright", _lib(py="playwright", js="@playwright/test|playwright"))
_skill("Cypress", r"cypress", _lib(js="cypress"), [(r"(^|/)cypress\.config\.\w+$", None)])
_skill(
    "Prometheus",
    r"prometheus",
    _lib(
        py="prometheus_client",
        js="prom-client",
        go=r"github\.com/prometheus/client_golang",
        java=r"io\.prometheus|io\.micrometer",
    ),
)
_skill(
    "Docker",
    r"docker(?:file)?s?|containers?|containeri[sz]ation",
    (),
    [(r"(^|/)([\w.-]+\.)?Dockerfile(\.[\w.-]+)?$", r"^\s*(?:FROM|from)\s+\S+")],
)
_skill(
    "Kubernetes",
    r"kubernetes|k8s|helm",
    (),
    [
        (r"\.ya?ml$", r"^kind:\s*(?:Deployment|StatefulSet|DaemonSet|Service|Ingress|CronJob|Job|Pod)\s*$"),
        (r"(^|/)Chart\.yaml$", r"^apiVersion:"),
    ],
)
_skill("Terraform", r"terraform", [((".tf",), r"""^\s*(?:resource|module|provider)\s+\"""")])
# a workflow is CI when it builds, tests or checks the code; one that only releases or labels is not
_CHECKS = (
    r"^(?!\s*(?:-\s+)?(?:key|name|path|uses|if|restore-keys):).*(?:\b(?:npm|npx|pnpm|yarn|bun|go|cargo|make|mvnw?|gradlew?|dotnet|mix|flutter|dart|swift|sbt|cmake|poetry|uv|python3?|bundle|bin/\w+|docker|terraform)\b.*"
    r"\b(?:test\w*|build|lint|check|verify|vet|compile|unittest|validate|rspec|rubocop|brakeman)\b|\b(?:pytest|tox|rspec|ctest|golangci-lint|ruff|mypy|jest|vitest)\b)"
)
_skill(
    "CI",
    r"ci(?:/cd)?|continuous integration|github actions|gitlab ci|jenkins|deployment pipelines?",
    (),
    [
        (r"^\.github/workflows/[^/]+\.ya?ml$", _CHECKS),
        (r"(^|/)\.gitlab-ci\.yml$", r"^\s*script:"),
        (r"(^|/)Jenkinsfile$", r"\bpipeline\b|\bnode\b"),
    ],
)
_skill(
    "AWS",
    r"aws|amazon web services",
    _lib(
        py="boto3|aiobotocore|aws_cdk",
        js=r"aws-sdk|@aws-sdk/[\w-]+|aws-cdk-lib",
        go=r"github\.com/aws/aws-sdk-go(?:-v2)?",
        java=r"software\.amazon\.awssdk|com\.amazonaws",
        rs=r"aws_sdk_\w+",
    )
    + [((".tf",), r"""^\s*resource\s+"aws_""")],
)
_skill(
    "GCP",
    r"gcp|google cloud",
    _lib(py=r"google\.cloud", js=r"@google-cloud/[\w-]+", go=r"cloud\.google\.com/go", java=r"com\.google\.cloud")
    + [((".tf",), r"""^\s*resource\s+"google_""")],
)
_skill(
    "Azure",
    r"azure",
    _lib(py="azure", js=r"@azure/[\w-]+", cs="Azure", java=r"com\.azure")
    + [((".tf",), r"""^\s*resource\s+"azurerm_""")],
)
_skill("NumPy", r"numpy", _lib(py="numpy"))
_skill("pandas", r"pandas", _lib(py="pandas"))
_skill("scikit-learn", r"scikit-learn|sklearn", _lib(py="sklearn"))
_skill("PyTorch", r"pytorch|torch", _lib(py="torch"))
_skill("TensorFlow", r"tensorflow|keras", _lib(py="tensorflow|keras"))
_skill(
    "machine learning",
    r"machine[ -]learning|deep learning|ml models?",
    _lib(py="sklearn|torch|tensorflow|keras|xgboost|lightgbm|catboost|jax"),
)
_skill("Transformers", r"hugging ?face|transformers", _lib(py="transformers"))
_skill("OpenCV", r"opencv|computer vision", _lib(py="cv2") + [((".cpp", ".cc", ".hpp"), r"^\s*#include\s*<opencv2/")])
_skill("Spark", r"(?:py|apache )?spark", _lib(py="pyspark", java=r"org\.apache\.spark"))
_skill("Airflow", r"airflow", _lib(py="airflow"))
_skill("CUDA", r"cuda", [((".cu", ".cuh"), r"__global__|__device__"), ((".cpp", ".cc", ".h"), r"^\s*#include\s*<cuda")])
_skill(
    "concurrency",
    r"concurren(?:cy|t)|multi-?threading|multi-?threaded|parallel programming",
    _lib(
        py=r"threading|asyncio|multiprocessing|concurrent\.futures",
        js="(?:node:)?worker_threads",
        go="sync|golang\\.org/x/sync",
        java=r"java\.util\.concurrent|kotlinx\.coroutines",
        rs=r"std::sync|std::thread|tokio|rayon|crossbeam",
    )
    + [
        (
            (".cpp", ".cc", ".cxx", ".hpp", ".h", ".c"),
            r"^\s*#include\s*<(?:thread|mutex|atomic|future|condition_variable|pthread\.h|omp\.h)>",
        )
    ],
)
_skill(
    "WebSockets",
    r"web ?sockets?",
    _lib(
        py="websockets?|socketio|flask_socketio",
        js=r"ws|socket\.io(?:-client)?",
        go=r"github\.com/gorilla/websocket|nhooyr\.io/websocket",
        rs="tokio_tungstenite|tungstenite",
    )
    + [((".js", ".jsx", ".ts", ".tsx"), r"\bnew\s+WebSocket\(")],
)
_skill("HTML", r"html5?", (), [(r"\.html?$", r"(?i)<(?:!doctype html|html|body|div|main|section)\b")])
_skill("CSS", r"css3?|sass|scss|tailwind(?:css)?", (), [(r"\.(?:css|scss|sass|less)$", r"[{:]")])
_skill("Android", r"android", _lib(java=r"androidx?"))
_skill("Flutter", r"flutter", [((".dart",), r"^\s*import\s+'package:flutter/")])
_skill(
    "Linux kernel",
    r"linux kernel|kernel modules?|ebpf",
    [((".c", ".h"), r"^\s*#include\s*<linux/(?:module|kernel|init|bpf)\.h>")],
)
SKILLS = {k: v[1] for k, v in _S.items()}

_LANG_WORDS = {
    "Python": r"python ?3?",
    "Java": r"java",
    "JavaScript": r"javascript|js|es6",
    "TypeScript": r"typescript",
    "Go": r"golang|go",
    "Rust": r"rust",
    "C++": r"c\+\+(?:\d\d)?|cpp",
    "C": r"c",
    "C#": r"c#",
    "Kotlin": r"kotlin",
    "Swift": r"swift",
    "Ruby": r"ruby",
    "PHP": r"php",
    "Scala": r"scala",
    "Dart": r"dart",
    "R": r"r",
    "Shell": r"bash|shell scripts?|shell scripting",
    "Elixir": r"elixir",
    "Haskell": r"haskell",
    "Julia": r"julia",
}
WORDS = dict(_LANG_WORDS, **{k: v[0] for k, v in _S.items()})
# also English words (or single letters): they count only when written as the name, see jobdesc.py
AMBIGUOUS = {
    "Go",
    "C",
    "R",
    "Swift",
    "Rust",
    "Ruby",
    "Dart",
    "Julia",
    "Express",
    "Spring",
    "React",
    "REST API",
    "Rails",
    "Flask",
    "Node.js",
    "Gin",
    "Spark",
    "Angular",
    "automated tests",
    "Docker",
    "Jest",
    "Scala",
    "Azure",
}
MIN_LINES = 100  # lines of code before a language counts as shown
TEST_FILE = re.compile(
    r"(^|/)(tests?|__tests__|spec|e2e)/|(^|/)(test_[^/]*|conftest)\.py$|(^|/)[^/]*_(test|spec)\.\w+$|\.(test|spec)\.\w+$|Tests?\.(java|kt|cs|swift|php)$|(^|/)tests?\.rs$",
    re.I,
)
SIDE_FILE = re.compile(
    r"(^|/)(migrations?|alembic|examples?|scripts?|docs?)/|(?-i:[a-z]Application\.(java|kt)$)|(^|/)application_\w+\.rb$",
    re.I,
)  # shown last: application code says more
NOT_OWN = re.compile(
    r"(^|/)\.(?!github/|gitlab-ci|circleci/)[^/]+/|(^|/)(testdata|fixtures?|node_modules|bower_components|vendor|third[_-]?party|external|deps|dist|build|out|target|\.?venv|env|"
    r"site-packages|Pods|generated|__generated__|\.next|public/lib|static/(?:lib|vendor|admin))/|"
    r"\.min\.(js|css)$|\.(pb|g|generated|freezed)\.\w+$|_pb2(_grpc)?\.py$|\.d\.ts$",
    re.I,
)


# tests that a project generator writes (Spring, Flutter, Xcode, Android Studio, Create React App, Angular, Nest): nobody's work
STUB_TEST = re.compile(
    r"\bcontextLoads\b|\btestExample\b|\btestPerformanceExample\b|Counter increments smoke test|\baddition_isCorrect\b|\buseAppContext\b|"
    r"renders learn react link|should create the app|should return \"Hello World!\""
)
# files a framework or tool wrote say so in their first lines
GENERATED = re.compile(
    r"auto-?generated|generated by|\bdo not (?:edit|modify)\b|@generated|This Dockerfile is designed for production, not development",
    re.I,
)
# an endpoint that only reports the process is alive (health, metrics, ping, the root page) or a WebSocket route says nothing about API design;
# a database address shown as a form placeholder says nothing about database work
_PROBE = re.compile(
    r"""["'`](?:[A-Z]+ )?/(?:api/)?(?:v\d+/)?(?:healthz?|readyz?|livez|ready|live|metrics|heartbeat|ping|version|hello)?/?(?:\{\$\})?["'`]|"""
    r"""["'`](?:[A-Z]+ )?/[^"'`\s]*\b(?:ws|websockets?)\b[^"'`\s]*["'`]|placeholder\s*=\s*\{?\s*["'`][^"'`]*postgres""",
    re.I,
)
_NOT_IN_TESTS = ("REST API", "PostgreSQL")
_TEST_DIR = re.compile(
    r"(^|/)(?:(?:[\w.-]*[_.-]|e2e)?test(?:s|ing|server|data|utils?|helpers?|support)?(?:[_.-][\w.-]*)?|bench(?:es|marks?)?)/",
    re.I,
)
_CI_FILE = re.compile(r"(^|/)(\.github|\.circleci)/|(^|/)\.gitlab-ci\.yml$|(^|/)Jenkinsfile$")
_TEST_SKILLS = ("automated tests", "JUnit", "Jest", "pytest", "Playwright", "Cypress")
_HASH = (".py", ".rb", ".sh", ".bash", ".yml", ".yaml", ".toml", ".properties", ".r", ".ex", ".exs", ".tf", ".jl")
_SLASH = (
    ".js",
    ".jsx",
    ".ts",
    ".tsx",
    ".mjs",
    ".cjs",
    ".vue",
    ".svelte",
    ".go",
    ".java",
    ".kt",
    ".kts",
    ".scala",
    ".rs",
    ".php",
    ".cs",
    ".c",
    ".cc",
    ".cpp",
    ".cxx",
    ".h",
    ".hpp",
    ".cu",
    ".cuh",
    ".swift",
    ".dart",
    ".prisma",
    ".css",
    ".scss",
    ".sass",
    ".less",
)


def code_rows(path, text):
    """The lines of a file with whole-line comments, block comments and docstrings blanked; line numbers stay the same."""
    ext = "." + path.rsplit(".", 1)[-1].lower() if "." in path.rsplit("/", 1)[-1] else ""
    rows, inside = text.split("\n"), None
    for i, row in enumerate(rows):
        s = row.strip()
        if inside:
            rows[i] = ""
            if inside in s:
                inside = None
        elif ext in _HASH or not ext:
            q = next((q for q in ('"""', "'''") if re.match(r"[rRbBuU]?" + q, s)), None) if ext == ".py" else None
            if q:
                rows[i] = ""
                inside = q if s.count(q) == 1 else None
            elif s.startswith("#"):
                rows[i] = ""
        elif ext in _SLASH and s.startswith("/*"):
            rows[i] = ""
            inside = None if "*/" in s else "*/"
        elif ext in _SLASH and s.startswith("//") or ext == ".sql" and s.startswith("--"):
            rows[i] = ""
    return rows


def not_theirs(path, text):
    return bool(NOT_OWN.search(path) or GENERATED.search("\n".join(text[:3000].split("\n")[:8])))


def _stub(rows):
    return any(STUB_TEST.search(r) for r in rows) and sum(1 for r in rows for e, rx in _TEST if re.search(rx, r)) <= 2


def language_of(path):
    ext = "." + path.rsplit(".", 1)[-1].lower() if "." in path.rsplit("/", 1)[-1] else ""
    return next((l for l, exts in LANGS.items() if ext in exts), None)


_LOADS = re.compile(r"""^\s*(?:@?import|from|#\s*include|(?:pub\s+)?use|using|library)\b|\brequire\(""")


def scan_names(files, names):
    """Skills outside the list above: {name: (path, line)} of the first line that imports something with that name."""
    rxs = {
        n: re.compile(
            r"(?<![a-z0-9])%s(?![a-z0-9])" % r"[-_. ]?".join(re.escape(x) for x in re.split(r"[-_. ]+", n)), re.I
        )
        for n in names
    }
    out = {}
    for path, text in sorted(files):
        if not language_of(path) or not_theirs(path, text):
            continue
        for i, row in enumerate(code_rows(path, text), 1):
            if len(row) < 500 and _LOADS.search(row):
                for n in names:
                    if n not in out and rxs[n].search(row):
                        out[n] = (path, i)
    return {k: [v] for k, v in out.items()}


def scan(files):
    """files: [(path, text)] -> {skill: [(path, line or 0)]}, best evidence first, plus lines of code per language."""
    found, lines = {}, {}
    per_lang = {}
    for path, text in sorted(files):
        if not_theirs(path, text):
            continue
        ext = "." + path.rsplit(".", 1)[-1].lower() if "." in path.rsplit("/", 1)[-1] else ""
        rows = code_rows(path, text)
        stub = bool(TEST_FILE.search(path)) and _stub(rows)
        lang = language_of(path)
        if lang:
            n = sum(1 for r in rows if r.strip())
            lines[lang] = lines.get(lang, 0) + n
            per_lang.setdefault(lang, []).append((-n, path))
        for skill, rules in SKILLS.items():
            if stub and skill in _TEST_SKILLS:
                continue
            for prx, exts, lrx in rules:
                if prx is not None and not prx.search(path) or exts is not None and ext not in exts:
                    continue
                if skill in _NOT_IN_TESTS and (
                    TEST_FILE.search(path)
                    or _TEST_DIR.search(path)
                    or skill == "PostgreSQL"
                    and _CI_FILE.search(path)
                    or skill == "REST API"
                    and re.search(r"(^|/)(websockets?|ws)/", path, re.I)
                ):
                    continue  # a route of a test server, or a database address for tests or CI, is not the person's service
                body = rows
                if skill in _NOT_IN_TESTS and ext == ".rs":
                    # Rust keeps unit tests in the source file, after #[cfg(test)]: addresses and routes there are test data
                    cut = next((i for i, r in enumerate(rows) if r.strip().startswith("#[cfg(test)]")), len(rows))
                    body = rows[:cut]
                hit = (
                    0
                    if lrx is None
                    else next(
                        (
                            i
                            for i, r in enumerate(body, 1)
                            if len(r) < 2000 and lrx.search(r) and not (skill in _NOT_IN_TESTS and _PROBE.search(r))
                        ),
                        None,
                    )
                )
                if (
                    hit is not None
                    and skill == "automated tests"
                    and ext in (".py", ".rb")
                    and not TEST_FILE.search(path)
                ):
                    hit = None  # a helper named test_connection() is not a test
                if hit is not None:
                    found.setdefault(skill, []).append((path, hit))
                    break
    for lang, n in lines.items():
        if n >= MIN_LINES:
            found[lang] = [(p, 0) for _, p in sorted(per_lang[lang])]
    return {
        k: sorted(v, key=lambda e: (bool(TEST_FILE.search(e[0])), bool(SIDE_FILE.search(e[0]))))[:8]
        for k, v in found.items()
    }, lines
