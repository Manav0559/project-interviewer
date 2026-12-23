"""Small helpers shared by the other modules: file reading, text normalisation, git."""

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


# words a shortened quote must not end on
_DANGLING = {
    "and",
    "or",
    "with",
    "to",
    "the",
    "a",
    "an",
    "of",
    "for",
    "in",
    "on",
    "by",
    "from",
    "into",
    "using",
    "that",
    "which",
    "but",
}


def quote_cut(text, most=150):
    """A short quote for a question: the whole text if it fits, else cut and marked with an ellipsis.

    The cut is at the last clause boundary, or at a word when that boundary would drop over 40% of the
    allowed length, and never leaves a dangling "and" or "with" at the end.
    """
    text = normalize(text).rstrip(" .!?;:")
    if len(text) <= most:
        return text
    head = text[:most]
    cut = max(head.rfind(sep) for sep in (". ", "; ", ", ", " - ", " (", ": "))
    head = head[:cut] if cut >= most * 0.6 else head.rsplit(" ", 1)[0]
    words = head.rstrip(" ,;:-(").split(" ")
    while len(words) > 3 and words[-1].lower() in _DANGLING:
        words.pop()
    return " ".join(words).rstrip(" ,;:-(") + "\u2026"


def git(repo_path, *args, check=True):
    """Run git read-only in a repository and return stdout as text."""
    done = subprocess.run(
        ["git", "-c", "safe.directory=*", "-c", "core.quotepath=off", "-C", repo_path] + list(args),
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    if check and done.returncode != 0:
        raise RuntimeError("git %s failed: %s" % (args[0], done.stderr.decode("utf-8", "replace").strip()))
    return done.stdout.decode("utf-8", "replace")


def plural(count, word):
    """Count and noun in the right number: "1 commit", "3 commits", "2 repositories"."""
    if count == 1:
        return "1 %s" % word
    if word.endswith("y") and word[-2:-1] not in "aeiou":
        return "%d %sies" % (count, word[:-1])
    return "%d %ss" % (count, word)
