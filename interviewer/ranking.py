"""Ranking: a pure function of the reports. No model, no randomness.

Order: verified ownership first (Author above Inconclusive above Not Author),
then the job fit levels, then the skill levels. Resume length, number of
projects and fluency are not inputs. Ties keep the candidate ids in order.
"""

VERDICT_SCORE = {"Author": 2, "Inconclusive": 1, "Not Author": 0}


def _levels(items):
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


def score(report):
    if not isinstance(report, dict):
        return (0, 0.0, 0.0, 0)
    v = VERDICT_SCORE.get(report.get("verdict"), 1)
    jf = _levels(report.get("job_fit") or [])
    jf_mean = round(sum(jf) / float(len(jf)), 3) if jf else 0.0
    skills = report.get("skills") or {}
    sk = _levels([skills.get(a) or {} for a in ("ownership", "understanding", "design_reasoning")])
    sk_mean = round(sum(sk) / 3.0, 3)
    authored = sum(1 for p in report.get("projects") or [] if isinstance(p, dict) and p.get("verdict") == "Author")
    return (v, jf_mean, sk_mean, min(authored, 1))


def rank_reports(job_description, reports):
    rows = []
    for item in reports:
        if not isinstance(item, dict):
            item = {}
        cid = item.get("candidate")
        rep = _clean(item.get("report"))
        rows.append((score(rep), cid, rep))
    rows.sort(key=lambda r: (-r[0][0], -r[0][1], -r[0][2], -r[0][3], str(r[1])))
    out = []
    for pos, (s, cid, rep) in enumerate(rows, 1):
        verdict = rep.get("verdict", "Inconclusive") if isinstance(rep, dict) else "Inconclusive"
        projs = [p for p in (rep.get("projects") or []) if isinstance(p, dict)]
        authored = [p.get("name") for p in projs if p.get("verdict") == "Author"]
        jf = [j for j in (rep.get("job_fit") or []) if isinstance(j, dict)]
        shown = [j for j in jf if isinstance(j.get("level"), int)]
        shown.sort(key=lambda j: (-j["level"], str(j.get("requirement"))))
        def short(req):
            r = str(req or "")
            return (r.split(":", 1)[0] if ":" in r[:50] else " ".join(r.split(",")[0].split()[:6])).strip()
        jf_txt = ", ".join("%s L%d" % (short(j.get("requirement")), j["level"]) for j in shown[:3]) or "no job fit level shown"
        own = {"Author": "Author (%s)" % ", ".join(str(a) for a in authored[:2]) if authored else "Author",
               "Inconclusive": "ownership Inconclusive, not treated as Not Author",
               "Not Author": "Not Author"}.get(verdict, verdict)
        reason = "%s; job fit %s (mean %.1f of 4, %d of %d requirements with a level); mean skill level %.1f" % (
            own, jf_txt, s[1], len(shown), len(jf), s[2])
        if verdict == "Inconclusive":
            above = [r for r in rows[:pos - 1] if r[0][0] == 1]
            below = [r for r in rows[pos:] if r[0][0] < 1]
            reason += "; uncertainty matters here: if confirmed as author this candidate could move above others with lower job fit" if rows[pos - 1:pos] and any(
                r[0][0] == 2 and r[0][1] < s[1] for r in rows[:pos - 1]) else "; the place rests on job fit only, since ownership is unconfirmed"
        out.append({"candidate": cid, "reason": reason + "."})
    return {"ranking": out}
