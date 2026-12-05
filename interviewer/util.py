"""Small helpers shared by every module: file reading, text normalisation, git."""

import re
import subprocess

_SPACE_RUN = re.compile(r"[ \t\r\n]+")


def read_text(path):
    """Read a file the way the harness does: UTF-8 with invalid bytes replaced."""
    with open(path, "rb") as handle:
        return handle.read().decode("utf-8", "replace")


def normalize(text):
    """Collapse whitespace exactly like the harness before comparing quotes."""
    return _SPACE_RUN.sub(" ", text).strip(" ")


def one_line(text, most=300):
    """Make text safe for one-line fields and keep it short."""
    text = normalize(text)
    if len(text) > most:
        cut = text[: most - 3].rsplit(" ", 1)[0]
        text = cut + "..."
    return text


def git(repo_path, *args, check=True):
    """Run git read-only in a repository and return stdout as text."""
    done = subprocess.run(
        ["git", "-c", "safe.directory=*", "-c", "core.quotepath=off", "-C", repo_path] + list(args),
        stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )
    if check and done.returncode != 0:
        raise RuntimeError("git %s failed: %s" % (args[0], done.stderr.decode("utf-8", "replace").strip()))
    return done.stdout.decode("utf-8", "replace")


def plural(count, word):
    if count == 1:
        return "1 %s" % word
    if word.endswith("y") and word[-2:-1] not in "aeiou":
        return "%d %sies" % (count, word[:-1])
    return "%d %ss" % (count, word)


WORD = re.compile(r"[A-Za-z][A-Za-z0-9_+#.-]*")


def words(text):
    return [w.lower().strip(".-") for w in WORD.findall(text)]
