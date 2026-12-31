"""Public data from GitHub's documented REST API, reduced to what the search needs before anything is kept.

- Every response goes through a `reduce` function first; only its result is cached or returned. Commit and contributor
  responses become counts, dates and commit ids, so no name or e-mail address is ever written to disk.
- A failed request raises Failed. It is never turned into an empty answer, so no verdict rests on a failure.
- Requests wait for the rate limit when the wait is short; otherwise OutOfRequests ends the search and the people not
  checked yet are reported as such.
"""

import hashlib
import http.client
import io
import json
import os
import re
import tarfile
import time
import urllib.error
import urllib.request

API = "https://api.github.com"
UA = "candidate-search/2.0 (public repository data only)"
MAX_WAIT = 120  # seconds
MAX_DOWNLOAD = 40 * 2**20  # compressed bytes of one repository
MAX_UNPACKED = 150 * 2**20
MAX_FILE = 300 * 1024
KEEP_DAYS = 7  # cached answers are deleted after this
TEXT = re.compile(
    r"\.(py|ipynb|jsx?|mjs|cjs|tsx?|vue|svelte|go|java|kts?|scala|rs|rb|php|cs|c|cc|cpp|cxx|h|hpp|cu|cuh|swift|dart|exs?|hs|jl|r|"
    r"sh|bash|sql|prisma|tf|ya?ml|toml|properties|html?|css|scss|sass|less)$|(^|/)([\w.-]+\.)?(Dockerfile|Jenkinsfile)(\.[\w.-]+)?$",
    re.I,
)


class Failed(Exception):
    pass


class OutOfRequests(Exception):
    pass


class GitHub(object):
    def __init__(self, cache, offline=False, token=None, sleep=time.sleep, now=time.time):
        self.cache, self.offline, self.token, self.calls = cache, offline, token, 0
        self.sleep, self.now, self.resume = sleep, now, {}
        os.makedirs(cache, exist_ok=True)
        if not offline:
            for f in os.listdir(cache):
                p = os.path.join(cache, f)
                if f.endswith((".json", ".tmp")) and now() - os.path.getmtime(p) > KEEP_DAYS * 86400:
                    os.remove(p)

    # ---- cache: one file per (request, reduction)
    def _file(self, key):
        return os.path.join(self.cache, hashlib.sha256(key.encode()).hexdigest()[:32] + ".json")

    def kept(self, key):
        try:
            with open(self._file(key), encoding="utf-8") as f:
                return {"v": json.load(f)["v"]}
        except (OSError, ValueError, KeyError, TypeError):  # missing, or cut off by an interrupted run
            return None

    def keep(self, key, value):
        tmp = self._file(key) + ".%d.tmp" % os.getpid()
        try:
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump({"v": value}, f)
            os.replace(tmp, self._file(key))
        except OSError:
            pass  # a full disk costs a repeated request, not the search
        return value

    # ---- requests
    def get(self, path, tag, reduce):
        """Cached result of reduce(body, last_page) for an API path; `tag` names the reduction."""
        key = path + " | " + tag
        old = self.kept(key)
        if old is not None:
            return old["v"]
        raw, headers = self._fetch(path)
        try:
            body = json.loads(raw.decode("utf-8", "replace")) if raw.strip() else None
            m = re.search(r'[?&]page=(\d+)[^>]*>;\s*rel="last"', headers.get("Link") or "")
            value = reduce(body, int(m.group(1)) if m else 1)
        except (ValueError, KeyError, TypeError, AttributeError) as e:
            raise Failed("unreadable answer (%s)" % type(e).__name__)
        return self.keep(key, value)

    def source(self, full_name, sha, tag, reduce):
        """reduce([(path, text)]) over the text files of one commit; the files are only held in memory."""
        key = "%s@%s | %s" % (full_name, sha, tag)
        old = self.kept(key)
        if old is not None:
            return old["v"]
        raw, _ = self._fetch("/repos/%s/tarball/%s" % (full_name, sha), MAX_DOWNLOAD)
        files, size = [], 0
        try:
            with tarfile.open(fileobj=io.BytesIO(raw), mode="r|gz") as tar:
                for m in tar:
                    size += m.size
                    if size > MAX_UNPACKED:
                        raise Failed("repository too large to read")
                    name = m.name.split("/", 1)[-1]
                    if m.isfile() and m.size <= MAX_FILE and TEXT.search(name):
                        files.append(_text(name, tar.extractfile(m).read()))
        except (tarfile.TarError, EOFError, OSError, ValueError) as e:
            raise Failed("unreadable archive (%s)" % type(e).__name__)
        return self.keep(key, reduce(files))

    def _fetch(self, path, limit=20 * 2**20):
        if self.offline:
            raise Failed("not in the cache (offline)")
        bucket = "search" if path.startswith("/search/") else "core"
        problem = "no answer"
        for attempt in range(3):
            self._pause(bucket)
            req = urllib.request.Request(
                API + path, headers={"User-Agent": UA, "Accept": "application/vnd.github+json"}
            )
            if self.token:
                req.add_unredirected_header("Authorization", "Bearer " + self.token)  # never sent to a redirect target
            self.calls += 1
            try:
                with urllib.request.urlopen(req, timeout=60) as r:
                    raw = r.read(limit + 1)
                    self._note(bucket, r.headers)
                size = r.headers.get("Content-Length")
                if size and size.isdigit() and len(raw) < min(int(size), limit):
                    raise http.client.IncompleteRead(raw)  # cut off: read(n) itself does not complain
                if len(raw) > limit:
                    raise Failed("answer too large")
                return raw, r.headers
            except urllib.error.HTTPError as e:
                problem = "HTTP %d" % e.code
                after = e.headers.get("Retry-After")
                limited = e.code in (403, 429) and (after or e.headers.get("X-RateLimit-Remaining") == "0")
                if limited:
                    self._note(bucket, e.headers)
                elif e.code == 401:
                    raise OutOfRequests("GitHub refuses the token (HTTP 401)")
                elif e.code < 500:
                    raise Failed(problem)  # this repository only: missing, blocked or empty
                else:
                    self.sleep(2**attempt)
            except (urllib.error.URLError, http.client.HTTPException, OSError) as e:
                problem = "network error (%s)" % type(e).__name__
                self.sleep(2**attempt)
        raise Failed(problem)

    def _note(self, bucket, headers):
        if headers.get("Retry-After"):
            self.resume[bucket] = self.now() + _number(headers["Retry-After"], 60)
        elif headers.get("X-RateLimit-Remaining") == "0":
            self.resume[bucket] = _number(headers.get("X-RateLimit-Reset"), self.now() + 60) + 1

    def _pause(self, bucket):
        wait = self.resume.pop(bucket, 0) - self.now()
        if wait > MAX_WAIT:
            self.resume[bucket] = self.now() + wait
            raise OutOfRequests(
                "GitHub's hourly request limit is used up for another %d minutes%s"
                % (wait // 60 + 1, "" if self.token else "; set GITHUB_TOKEN for a higher limit")
            )
        if wait > 0:
            self.sleep(wait)


def _number(text, default):
    try:
        return float(text)
    except (TypeError, ValueError):
        return default


def _text(name, data):
    text = data.decode("utf-8", "replace")
    if name.lower().endswith(".ipynb"):  # the code cells of a notebook, as a Python file
        try:
            cells = json.loads(text).get("cells", [])
            text = "\n".join(
                "".join(c.get("source", [])) for c in cells if isinstance(c, dict) and c.get("cell_type") == "code"
            )
        except (ValueError, AttributeError, TypeError):
            text = ""
        name += ".py"
    return name, text
