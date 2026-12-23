"""Parse the resume (projects, links, dates, bullets) and the job description (requirements).

Only layout is used, never names or wording that identify a person: the
parser looks for a projects section, title lines, links and bullets.
"""

import re

_URL = re.compile(r"(?:https?://)?[A-Za-z0-9.-]+\.[A-Za-z]{2,}/[^\s|)\]>,]+")
_BULLET = re.compile(r"^\s*(?:[-*•●–]|\d+[.)])\s+(\S.*)$")
_TITLE_END = re.compile(r"\s+(?:[-|–—:]+)(?:\s+|$)")
_MONTHS = {
    m: i + 1 for i, m in enumerate(["jan", "feb", "mar", "apr", "may", "jun", "jul", "aug", "sep", "oct", "nov", "dec"])
}
_DATE = re.compile(r"\b(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Sept|Oct|Nov|Dec)[a-z]*\.?\s+(\d{4})\b", re.I)
_YEAR_ONLY = re.compile(r"\b(20\d\d)\b")

# last word of a short line with a colon that makes it a section name; and complete section names
_SECTION_WORDS = {
    "project",
    "projects",
    "experience",
    "experiences",
    "education",
    "skills",
    "work",
    "employment",
    "internship",
    "internships",
    "publications",
    "achievements",
    "awards",
    "certifications",
    "summary",
    "objective",
    "contact",
    "interests",
    "activities",
    "languages",
    "coursework",
    "leadership",
    "volunteering",
    "honors",
    "honours",
    "references",
    "profile",
}
_STANDARD = {
    "projects",
    "personal projects",
    "academic projects",
    "selected projects",
    "key projects",
    "side projects",
    "experience",
    "work experience",
    "professional experience",
    "education",
    "skills",
    "technical skills",
    "achievements",
    "awards",
    "certifications",
    "publications",
    "summary",
    "objective",
    "contact",
    "interests",
    "activities",
    "languages",
    "coursework",
    "leadership",
    "internships",
    "employment",
    "volunteering",
    "honors",
    "references",
    "profile",
    "work history",
    "employment history",
    "technologies",
    "tools",
    "tech stack",
    "frameworks",
    "technical skills and tools",
    "skills and tools",
}


def _is_header(line):
    """True for a section heading: Markdown, all capitals, or a known section name."""
    s = line.strip().strip("#").strip()
    if not s or len(s) > 40:
        return False
    if line.lstrip().startswith("#"):
        return True
    letters = [c for c in s if c.isalpha()]
    if bool(letters) and all(c.isupper() for c in letters):
        return True
    if line.startswith((" ", "\t")) or _BULLET.match(line):
        return False
    t = re.sub(r"[^a-z ]+", " ", s.lower()).split()
    if not t or len(t) > 4:
        return False
    if " ".join(t) in _STANDARD:
        return True
    # a colon-terminated short line ending in a section word ("Open-source projects:"); bold alone is not
    # enough, since project titles are often bold ("**E-commerce Customer Experience**")
    return s.rstrip("*_ ").endswith(":") and len(t) <= 3 and t[-1] in _SECTION_WORDS


_INLINE_LABEL = re.compile(r"^\s*\**([A-Za-z][A-Za-z ]{1,30}?)\**\s*:\s*\S")


def _is_inline_label(line):
    """A section name written inline before its content ("Skills: Python, SQL"), which ends the projects section
    in a resume with no heading after it. A project title is never a standard section name."""
    m = _INLINE_LABEL.match(line)
    if not m or _BULLET.match(line):
        return False
    name = " ".join(m.group(1).lower().split())
    return name in _STANDARD and "project" not in name


# written inside a project as often as after the last one ("Tech Stack: React, Node" under a title)
_TECH_LABELS = {"technologies", "tools", "tech stack", "frameworks", "languages"}


def _is_tech_line(line):
    """True for an inline list of technologies under a project."""
    m = _INLINE_LABEL.match(line)
    return bool(m) and not _BULLET.match(line) and " ".join(m.group(1).lower().split()) in _TECH_LABELS


def _month_index(text):
    """(start, end) as year*12+month-1, from the dates written on a line, or (None, None)."""
    found = [(int(y), _MONTHS[m[:3].lower()]) for m, y in _DATE.findall(text)]
    if found:
        idx = [y * 12 + m - 1 for y, m in found]
        return min(idx), max(idx)
    years = [int(y) for y in _YEAR_ONLY.findall(text)]
    if years:
        return min(years) * 12, max(years) * 12 + 11
    return None, None


def clean_name(line):
    """Project name from a title line: no markdown marks, links, dates or trailing description."""
    t = re.sub(r"^[#*>\s]+", "", line).strip()
    t = _URL.sub(" ", t)
    t = re.sub(r"\(\s*\)|\[\s*\]", " ", t)
    t = re.sub(r"\*\*|__|`", "", t)
    name = _TITLE_END.split(t, 1)[0].strip(" :-|,(")
    name = re.sub(r"\s*\((?:[^)]*\d{4}[^)]*)\)\s*$", "", name).strip()
    return name or t.strip() or line.strip()


def url_key(url):
    """Comparable form of a link: host/path without scheme, www, .git or trailing slash."""
    u = re.sub(r"^https?://", "", url.strip().lower())
    u = re.sub(r"^www\.", "", u)
    u = re.sub(r"(\.git)?/*$", "", u)
    return u


class Project(object):
    """One project of the resume: name, links, bullets, dates and the repository matched to it."""

    def __init__(self, title_line):
        self.title_line = title_line.strip()
        self.name = clean_name(self.title_line)
        self.urls = []
        self.bullets = []
        self.lines = [self.title_line]
        self.start, self.end = _month_index(self.title_line)
        self.repo = None

    def add_line(self, line):
        """Take in one line written under the title: links, a bullet or its wrapped rest, and the dates."""
        self.lines.append(line.strip())
        for u in _URL.findall(line):
            self.urls.append(u.rstrip(".,;"))
        m = _BULLET.match(line)
        if m:
            self.bullets.append(m.group(1).strip())
        elif self.bullets and line.startswith((" ", "\t")) and line.strip():
            self.bullets[-1] = self.bullets[-1] + " " + line.strip()
        if self.start is None:
            self.start, self.end = _month_index(line) if not _URL.search(line) else (None, None)

    @property
    def text(self):
        return "\n".join(self.lines)


def _title_like(text):
    """A numbered line that names a project ("Task Tracker | Python, 2024"), not an achievement sentence."""
    t = text.strip()
    return len(t.split()) <= 8 and not t.rstrip(")").endswith((".", "!", "?", ";")) and not re.search(r"\d+\s*%", t)


# words that make a plain sentence of the job description a requirement
_REQ_WORDS = re.compile(
    r"\b(experience|knowledge|familiar|proficien|ability|able to|understanding|years?|skills?|"
    r"must|should|comfortable|strong|solid|expertise|fluency|fluent|hands-on|background in|"
    r"degree|required|preferred|plus|bonus)",
    re.I,
)


def parse_projects(resume_text, repos):
    """Projects of the resume, each matched to at most one repository."""
    lines = resume_text.split("\n")
    start = None
    for i, line in enumerate(lines):
        if _is_header(line) and "project" in line.lower():
            start = i + 1
            break
    projects = []
    if start is not None:
        cur = None
        blank = True
        for line in lines[start:]:
            after_blank, blank = blank, not line.strip()
            # right under a project's lines; after a blank line it starts a section of its own
            if projects and not after_blank and _is_tech_line(line):
                continue  # neither a project nor the end of the section: the next project may follow
            if _is_header(line) or _is_inline_label(line):
                break
            if not line.strip():
                continue
            bullet = _BULLET.match(line)
            if bullet and re.match(r"\d+[.)]\s", line) and _title_like(bullet.group(1)):  # "1. Task Tracker"
                bullet = None
                line = re.sub(r"^\d+[.)]\s+", "", line)
            only_url = _URL.fullmatch(line.strip()) is not None
            if not bullet and not only_url and not line.startswith((" ", "\t")):
                cur = Project(line)
                for u in _URL.findall(line):
                    cur.urls.append(u.rstrip(".,;"))
                projects.append(cur)
            elif cur is not None:
                cur.add_line(line)
    _match_repos(projects, repos, lines)
    # Repos linked anywhere in the resume but not inside a parsed project become projects.
    used = {p.repo for p in projects if p.repo}
    for repo in repos:
        if repo.name in used:
            continue
        key = url_key(repo.url)
        for i, line in enumerate(lines):
            if key and (key in url_key(line).replace(" ", "") or key in line.lower()):
                before = _URL.split(line)[0].strip(" :-|(")
                if before and len(before.split()) <= 6 and not _BULLET.match(line):
                    title = before
                elif (
                    _URL.fullmatch(line.strip())
                    and i > 0
                    and lines[i - 1].strip()
                    and not _URL.search(lines[i - 1])
                    and not _BULLET.match(lines[i - 1])
                    and len(lines[i - 1].split()) <= 12
                ):
                    title = lines[i - 1]
                else:
                    title = repo.name
                p = Project(title)
                p.urls.append(repo.url)
                p.repo = repo.name
                projects.append(p)
                used.add(repo.name)
                break
    # Every supplied repository is the candidate's: one the resume never names or links (an image-only resume,
    # no projects section) still becomes a project, titled by the repository name.
    for repo in repos:
        if repo.name not in used:
            p = Project(repo.name)
            if repo.url:
                p.urls.append(repo.url)
            p.repo = repo.name
            projects.append(p)
            used.add(repo.name)
    # Two projects with one title get different names, since the report refers to projects by name.
    taken = set()
    for p in projects:
        base = p.name or "Project"
        name, k = base, 1
        while name in taken:
            k += 1
            name = "%s (%d)" % (base, k)
        p.name = name
        taken.add(name)
    return projects


def _match_repos(projects, repos, lines):
    """Set the repository of each project: first by its links, then by its name or the end of a link."""
    by_key = {url_key(r.url): r.name for r in repos if r.url}
    used = set()
    for p in projects:
        for u in p.urls:
            name = by_key.get(url_key(u))
            if name and name not in used:
                p.repo = name
                used.add(name)
                break
    # the repository name equals a slug of the project name, or a link ends like the repository's address
    for p in projects:
        if p.repo:
            continue
        slug = re.sub(r"[^a-z0-9]+", "-", p.name.lower()).strip("-")
        for r in repos:
            if r.name in used:
                continue
            tail = url_key(r.url).rsplit("/", 1)[-1] if r.url else ""
            if r.name.lower() in (slug, slug.replace("-", "")) or (
                tail and any(url_key(u).endswith("/" + tail) for u in p.urls)
            ):
                p.repo = r.name
                used.add(r.name)
                break


def handles(projects, repos):
    """Account names of the candidate taken from the links in the resume."""
    out = []
    for p in projects:
        for u in p.urls:
            parts = url_key(u).split("/")
            if len(parts) >= 3 and parts[1] not in out:
                out.append(parts[1])
    return out


class Requirement(object):
    """One requirement of the job; its label is the part before a colon ("Python: clear scripts" -> "Python")."""

    def __init__(self, text, must):
        self.text = text
        self.must = must
        head = text.split(":", 1)[0] if ":" in text[:60] else text
        self.label = head.strip()

    def __repr__(self):
        return "Requirement(%r, must=%r)" % (self.label, self.must)


def parse_requirements(jd_text):
    """Up to 20 requirements: bullets and table rows under requirement-like headings, else sentences there that
    read like a requirement, else every bullet of the text."""
    reqs, sentences = [], []
    section = None
    must = True
    last_bullet = False
    for line in jd_text.split("\n"):
        s = line.strip()
        low = s.lower().strip("#*: ")
        if s.startswith("#") or (s.endswith(":") and not _BULLET.match(s)) or (s.startswith("**") and s.endswith("**")):
            if any(
                k in low
                for k in (
                    "requirement",
                    "must",
                    "nice",
                    "good to have",
                    "qualification",
                    "skills",
                    "you have",
                    "what we look",
                    "bonus",
                    "preferred",
                )
            ):
                section = "req"
                must = not any(k in low for k in ("nice", "good to have", "bonus", "preferred", "plus"))
            elif s.startswith("#"):
                section = None
            continue
        m = _BULLET.match(line)
        if m and section == "req":
            reqs.append(Requirement(m.group(1).strip(), must))
            last_bullet = True
            continue
        if section == "req" and last_bullet and s and line.startswith((" ", "\t")) and not s.startswith("|"):
            r = reqs[-1]  # a bullet wrapped onto an indented line: the rest of the same requirement
            reqs[-1] = Requirement(r.text + " " + s, r.must)
            continue
        last_bullet = False
        if section == "req" and s.startswith("|") and not re.fullmatch(r"[|:\-\s]+", s):
            cells = [c.strip() for c in s.strip("|").split("|") if c.strip()]
            if cells and cells[0].lower() not in ("skill", "requirement", "requirements", "technology", "area"):
                reqs.append(Requirement(" ".join(cells[:2]) if len(cells) > 1 else cells[0], must))
        elif (
            section == "req"
            and s
            and not line.startswith((" ", "\t"))
            and not s.startswith("|")
            and len(s) > 15
            and _REQ_WORDS.search(s)
        ):  # a requirement written as a sentence
            sentences.append(Requirement(s, must))
    if not reqs:  # only when no requirement is a bullet or table row: a wrapped bullet is never a sentence
        reqs = sentences
    if not reqs:
        for line in jd_text.split("\n"):
            m = _BULLET.match(line)
            if m and len(m.group(1)) > 15:
                reqs.append(Requirement(m.group(1).strip(), True))
    return reqs[:20]
