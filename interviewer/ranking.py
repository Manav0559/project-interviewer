"""Ranking: a pure function of the reports. No model, no randomness.

Order: verified ownership first (Author above Inconclusive above Not Author),
then the job fit levels (a must-have requirement of the job description counts
twice as much as a nice-to-have one), then the skill levels. Resume length, number of
projects and fluency are not inputs. Ties keep the candidate ids in order.
Resume claims the repositories contradict are stated in the reason and never
change the order: a wrong claim check must not cost a candidate a place.
"""

import re

VERDICT_SCORE = {"Author": 2, "Inconclusive": 1, "Not Author": 0}
MUST_WEIGHT, NICE_WEIGHT = 2, 1

# the sentence verdict.build_report writes in the summary
_CONTRADICTED = re.compile(r"\b(\d+) resume claims? contradicted by the repositories")


def _norm(text):
    """Text compared without case or spacing differences."""
    return " ".join(str(text or "").lower().split())


def _weights(job_description):
    """Requirement text -> weight, from the job description's must-have and nice-to-have sections."""
    try:
        from .resume import parse_requirements
        from .util import one_line, read_text

        path = job_description.get("path") if isinstance(job_description, dict) else job_description
        text = read_text(path) if path else ""
        out = {}
        for r in parse_requirements(text):  # the same text listed twice counts as must-have if either says so
            k = _norm(one_line(r.text, 300))
            out[k] = max(out.get(k, 0), MUST_WEIGHT if r.must else NICE_WEIGHT)
        return out
    except Exception:  # an unreadable job description: every requirement counts the same
        return {}


def _levels(items):
    """The level of each item; a missing level counts 0."""
    vals = [x.get("level") for x in items if isinstance(x, dict)]
    return [v if isinstance(v, int) else 0 for v in vals]


def _clean(report):
    """A report with the expected container types (a broken or partial report ranks as Inconclusive, no levels)."""
    if not isinstance(report, dict):
        return {"verdict": "Inconclusive"}
    r = dict(report)
    if r.get("verdict") not in VERDICT_SCORE:
        r["verdict"] = "Inconclusive"
    for key in ("job_fit", "projects"):
        if not isinstance(r.get(key), list):
            r[key] = []
    if not isinstance(r.get("skills"), dict):
        r["skills"] = {}
    return r


def score(report, weights=None):
    """The ranking key, highest first: (verdict, weighted mean job fit, mean skill level, any project Author)."""
    if not isinstance(report, dict):
        return (0, 0.0, 0.0, 0)
    v = VERDICT_SCORE.get(report.get("verdict"), 1)
    items = [x for x in (report.get("job_fit") or []) if isinstance(x, dict)]
    w = [(weights or {}).get(_norm(x.get("requirement")), NICE_WEIGHT if weights else 1) for x in items]
    jf = _levels(items)
    jf_mean = round(sum(a * b for a, b in zip(jf, w)) / float(sum(w)), 3) if jf else 0.0
    skills = report.get("skills") or {}
    sk = _levels([skills.get(a) or {} for a in ("ownership", "understanding", "design_reasoning")])
    sk_mean = round(sum(sk) / 3.0, 3)
    authored = sum(1 for p in report.get("projects") or [] if isinstance(p, dict) and p.get("verdict") == "Author")
    return (v, jf_mean, sk_mean, min(authored, 1))


def _short(requirement):
    """The label of a requirement, or its first six words."""
    r = str(requirement or "")
    return (r.split(":", 1)[0] if ":" in r[:50] else " ".join(r.split(",")[0].split()[:6])).strip()


def _source(item):
    """Where a job fit level comes from: the answers cited for it, or the code."""
    ts = sorted(
        {e.get("turn") for e in (item.get("evidence") or []) if isinstance(e, dict) and isinstance(e.get("turn"), int)}
    )
    return " (turn %s)" % ", ".join(map(str, ts[:2])) if ts else " (code)"


def rank_reports(job_description, reports):
    """Order the candidates and state for each one, in a sentence, what its place rests on."""
    weights = _weights(job_description)
    rows = []
    for item in reports:
        if not isinstance(item, dict):
            item = {}
        cid = item.get("candidate")
        rep = _clean(item.get("report"))
        rows.append((score(rep, weights), cid, rep))
    rows.sort(key=lambda r: (-r[0][0], -r[0][1], -r[0][2], -r[0][3], str(r[1])))
    out = []
    for pos, (s, cid, rep) in enumerate(rows, 1):
        verdict = rep.get("verdict", "Inconclusive") if isinstance(rep, dict) else "Inconclusive"
        projs = [p for p in (rep.get("projects") or []) if isinstance(p, dict)]
        authored = [p.get("name") for p in projs if p.get("verdict") == "Author"]
        jf = [j for j in (rep.get("job_fit") or []) if isinstance(j, dict)]
        shown = [j for j in jf if isinstance(j.get("level"), int)]
        shown.sort(key=lambda j: (-weights.get(_norm(j.get("requirement")), 1), -j["level"], str(j.get("requirement"))))

        def must(j):
            return " must-have" if weights.get(_norm(j.get("requirement"))) == MUST_WEIGHT else ""

        jf_txt = (
            ", ".join("%s%s L%d%s" % (_short(j.get("requirement")), must(j), j["level"], _source(j)) for j in shown[:3])
            or "no job fit level shown"
        )
        own = {
            "Author": "Author (%s)" % ", ".join(str(a) for a in authored[:2]) if authored else "Author",
            "Inconclusive": "ownership Inconclusive, not treated as Not Author",
            "Not Author": "Not Author",
        }.get(verdict, verdict)
        reason = (
            "%s; job fit %s (weighted mean %.1f of 4, must-haves count double; %d of %d requirements with a level); "
            "mean skill level %.1f" % (own, jf_txt, s[1], len(shown), len(jf), s[2])
        )
        if verdict == "Inconclusive":
            if any(r[0][0] == 2 and r[0][1] < s[1] for r in rows[: pos - 1]):
                reason += (
                    "; uncertainty matters here: if confirmed as author this candidate could move above others "
                    "with lower job fit"
                )
            else:
                reason += "; the place rests on job fit only, since ownership is unconfirmed"
        tied = [str(r[1]) for r in rows if r[0] == s and r[1] != cid]
        if tied:
            reason += "; tied on every ranking score with %s, so the order among them follows the candidate id only" % (
                ", ".join(tied[:3])
            )
        m = _CONTRADICTED.search(str(rep.get("summary") or ""))
        if m:
            n = int(m.group(1))
            reason += (
                "; %d resume claim%s contradicted by the repositories (see the report; does not change the place)"
                % (n, "" if n == 1 else "s")
            )
        out.append({"candidate": cid, "reason": reason + "."})
    return {"ranking": out}
