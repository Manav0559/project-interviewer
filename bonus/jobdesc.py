"""Step 1: read a job description. Refuse it with the reasons when it is too vague, else list what can be checked.

Each requirement becomes groups of skills. "PostgreSQL or MySQL" is one group that either skill satisfies;
"Python and Docker" is two groups and both are needed.
"""
import os, re, sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from interviewer.resume import parse_requirements   # noqa: E402
from bonus.skills import AMBIGUOUS, LANGS, WORDS    # noqa: E402

VAGUE = re.compile(r"\b(rock ?star|ninja|guru|wizard|passionate|self[- ]starter|team player|fast learner|quick learner|go[- ]getter|"
                   r"hard[- ]working|good communication|wear many hats|hit the ground running|positive attitude|great attitude|"
                   r"modern technolog(?:y|ies)|latest technolog(?:y|ies)|cutting[- ]edge|tech[- ]savvy|all-rounder)\b", re.I)
NICE = re.compile(r"\b(nice[- ]to[- ]have|good[- ]to[- ]have|is a plus|are a plus|a plus\b|is a bonus|bonus(?: points)?|preferred|preferably|ideally|optional|"
                  r"(?:is|are|be|also) (?:useful|helpful|welcome|desirable|beneficial|an advantage)|desirable|but (?:is |are )?not (?:required|essential|necessary|mandatory))\b", re.I)
# headings written in other words than the interviewer's parser knows
_HEAD = re.compile(r"^[\s#*_]*(?:(?P<nice>desirable|desired|optional|extras?|pluses|advantageous|helpful|useful|nice extras?)|"
                   r"(?P<must>required|essentials?|mandatory|minimum|you bring|what you(?:'|’)?(?:ll)? (?:bring|need)|you(?:'|’)ll need|you need|your profile|about you|who you are|tech(?:nical)? stack|stack))"
                   r"(?: (?:skills?|experience|knowledge|criteria))?[\s*_]*(?P<end>:?)[\s*_]*$", re.I)
NOT_WANTED = re.compile(r"\b(?:no need (?:for|to know)|not (?:required|needed|necessary|looking for)|(?:do not|don't|doesn't|does not) (?:need|require|use|want)|"
                        r"without|rather than|instead of|not|no)\s+(?:any\s+|prior\s+)*(?:experience (?:with|in)\s+|knowledge of\s+)?$", re.I)
NOT_WANTED_AFTER = re.compile(r"^(?![^.;]*\b(?:helpful|useful|plus|welcome|bonus)\b)[^.;,]{0,30}\b(?:is|are) not (?:required|needed|necessary)\b", re.I)
# a word of the trade right after an ambiguous name ("Swift developer", "Spring Boot", "Go services")
TRADE = re.compile(r"^\s*(?:\d(?:\.\d+)?\b|developers?|engineers?|programm\w+|services?|codebase|code|apps?|applications?|apis?|boot|framework|backend|"
                   r"frontend|components?|microservices?|language|projects?|native|hooks|modules?)\b", re.I)
SEP = re.compile(r"^\s*(?:,\s*(?:and|or)?|/|\bor\b|\band\b|&|\+|\()\s*$", re.I)
GENERIC = {"HTML", "CSS", "Shell", "automated tests", "CI"}     # too common to search for on their own


def _candidates(text):
    """(start, end, skill, written) for every name in the text, the longest first at each place."""
    hits = []
    for skill, rx in WORDS.items():
        for m in re.finditer(r"(?<![\w.#+-])(?:%s)(?![\w#+]|-\w)" % rx, text, re.I):
            hits.append((m.start(), m.end(), skill, m.group(0)))
    hits.sort(key=lambda h: (h[0], -(h[1] - h[0]), h[2]))
    out = []
    for h in hits:
        if not out or h[0] >= out[-1][1]:
            out.append(h)
    return out


def _sure(h, text):
    """Is an ambiguous name certainly the technology here, without looking at its neighbours?"""
    s, e, skill, w = h
    if skill not in AMBIGUOUS or re.search(r"\.?js$|golang|\brestful|dockerfile|containeri|gin-gonic|\bapis?\b|(?:unit|integration|automated|e2e)", w, re.I):
        return True
    if skill == "automated tests":
        return bool(re.search(r"\b(?:writ\w+|automat\w+|code|your own|pytest|junit)\b", text, re.I)) or not text[:s].strip() and text[e:e + 1] == ":"
    if skill == "REST API":
        return w.startswith("REST") and not w.startswith("REST ") or bool(re.match(r"rest(?:ful)? api|web service|http api|web api|backend api", w, re.I))
    if skill == "Docker":
        return True if w.lower().startswith("docker") else bool(re.search(r"\bcontaineri[sz]ed?\b|software containers?", text, re.I))
    if not w[:1].isupper():
        return False
    if re.match(r"\s*(?:\d{4}|semester|intake|term|season|break)\b", text[e:]):
        return False
    starts = not re.sub(r"[\s*_\-•]+", "", re.split(r"[.!?]\s", text[:s])[-1])
    if not starts:
        return True
    return bool(re.match(r"\s*(?:[:,/(]|$|or\b)", text[e:]) or TRADE.match(text[e:]))


def skills_in(text):
    """Skill groups named in one requirement, in order: [[alternatives], ...]."""
    hits = [h for h in _candidates(text)
            if not NOT_WANTED.search(text[:h[0]]) and not NOT_WANTED_AFTER.match(text[h[1]:])]
    ok = [_sure(h, text) for h in hits]
    changed = True
    while changed:                   # in a list ("go, postgres, docker") a certain neighbour makes the next name certain
        changed = False
        for i in range(len(hits)):
            if not ok[i] and any(0 <= j < len(hits) and ok[j] and SEP.match(text[min(hits[i][1], hits[j][1]):max(hits[i][0], hits[j][0])])
                                 for j in (i - 1, i + 1)):
                ok[i] = changed = True
    hits = [h for h, k in zip(hits, ok) if k]
    has_or = bool(re.search(r"\bor\b|/", text))
    runs = []
    for h in hits:
        gap = text[runs[-1][-1][1]:h[0]] if runs else ""
        if runs and SEP.match(gap) and not (has_or and re.search(r"\band\b|&|\+", gap)):    # "A or B and C": C stands alone
            runs[-1].append(h)
        else:
            runs.append([h])
    groups = []
    for run in runs:
        between = [text[a[1]:b[0]].lower() for a, b in zip(run, run[1:])]
        example = re.search(r"\b(?:such as|e\.g\.?,?|like|for example|one of|any of|similar to)\s*\(?$", text[:run[0][0]].rstrip(), re.I)
        if len(run) > 1 and (example or any(re.search(r"\bor\b|/", b) for b in between)):
            groups.append(sorted(set(h[2] for h in run), key=[h[2] for h in run].index))
        else:
            groups += [[h[2]] for h in run]
    out = []
    for g in groups:
        if g not in out and not (len(g) == 1 and any(g[0] in o for o in out)):
            out.append(g)
    return out


def _headings(text):
    """The same text with its headings in the two forms the parser knows."""
    out = []
    for line in text.split("\n"):
        m = _HEAD.match(line)
        out.append(("## Nice to have" if m.group("nice") else "## Requirements") if m else line)
    return "\n".join(out)


def _prose(text):
    """Requirements of a description without a requirement list: the sentences that name something checkable."""
    out = []
    for s in re.split(r"(?<=[.!?])\s+|\n+", text):
        s = s.strip(" -*#")
        if s and skills_in(s):
            for part in re.split(r";\s+", s):
                out.append((part, not NICE.search(part)))
    return out


def assess(jd_text):
    reqs = [(r.text, r.must and not NICE.search(r.text)) for r in parse_requirements(_headings(jd_text))]
    if not any(skills_in(t) and m for t, m in reqs):
        have = set(t for t, _ in reqs)
        reqs += [x for x in _prose(jd_text) if not any(x[0] in t or t in x[0] for t in have)]
    must, nice, unchecked = [], [], []
    for text, is_must in reqs:
        groups = skills_in(text)
        if not groups:
            if text not in unchecked:
                unchecked.append(text)
        else:
            (must if is_must else nice).append({"text": text, "skills": groups})
    names = sorted(set(s for r in must + nice for g in r["skills"] for s in g))
    searchable = sorted(set(s for r in must for g in r["skills"] for s in g) - GENERIC)
    groups = set(tuple(g) for r in must + nice for g in r["skills"])
    reasons = []
    if not reqs:
        reasons.append("no requirement is stated")
    if not must:
        reasons.append("no must-have requirement names a language, a technology or a skill that shows in code")
    elif len(groups) < 2:
        reasons.append("only one checkable skill is named (%s): it would match almost anyone who uses it" % " or ".join(names))
    elif not searchable:
        reasons.append("the must-have skills (%s) are too general to search for" % ", ".join(names))
    buzz = sorted(set(m.group(0).lower() for m in VAGUE.finditer(jd_text)))
    if reasons and buzz:
        reasons.append("it relies on words that cannot be checked: %s" % ", ".join(buzz))
    return {"refused": bool(reasons), "reasons": reasons, "must": must, "nice": nice, "cannot_be_checked": unchecked}


def languages(plan):
    return [s for r in plan["must"] for g in r["skills"] for s in g if s in LANGS and s != "Shell"]
