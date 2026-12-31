"""The final report: verdicts, levels and the evidence behind each.

Rules, in order of importance:
- Inconclusive is the default. A verdict needs both the repository and the conversation.
- Not Author needs three things: the history does not show the candidate building the project (no
  commits of theirs, or one bulk commit), three answers about it had nothing specific and none was even
  partly specific, and the candidate said the work was not their own. A nervous or brief genuine author
  with a real history is never marked Not Author: false accusations cost more than missed cheaters.
- Author needs a history that shows the candidate's work, at least two answers about the project and at
  least one specific answer (or two partly specific ones and no weak one). When history questions were
  asked, one of their answers must support authorship too (good_history_answer). With a history that does
  not show the work, only three specific answers and none that disowns it are enough.
"""

import re

from . import judge as J
from .questions import AI_ONLY_MIN, MAX_FOLLOWUPS
from .util import one_line, plural

AREAS3 = ("ownership", "understanding", "design_reasoning")
MIN_PROJECT_ANSWERS = 2  # answers about the project (job-fit answers not counted) needed before it can be Author
NOT_AUTHOR_EMPTY = 3  # answers with nothing specific needed (with a history that does not show the work)
# questions about the history, by the first part of their kind ("no" is "no_commits", "fix_f" is a follow-up on "fix")
HISTORY_KINDS = ("fix", "why", "team", "bulk", "span", "no", "build")
# an answer that names a course as the source; used only in a project marked as course or tutorial material
COURSE_ADMISSION = re.compile(
    r"\b(tutorials?|courses?|videos?|series|books?|lessons?|chapters?|bootcamp|udemy|coursera|youtube)\b", re.I
)


def _q(t, *ok):
    """True when the answer of this turn has one of the given qualities."""
    return t["j"] is not None and t["j"].quality in ok


def _hist_exp(t):
    """True when this turn is a history question whose answer supports authorship."""
    return (
        t["j"] is not None
        and t["q"] is not None
        and t["q"].kind.split("_")[0] in HISTORY_KINDS
        and good_history_answer(t["j"])
    )


# (name, threshold, source, raw signal over the interview's turns, what the raw value counts)
JUDGE_HEURISTICS = [
    (
        "answer judge: facts needed for a specific answer",
        "%g (one more on level 3-4 questions when no reason is given; the answer must name an expected term unless "
        "the question expects fewer than 2 new terms)" % J.STRONG_FACTS,
        "Facts = expected terms of the question named in the answer (1 each) + other identifiers of the repository (%g "
        "each, a plain English word found in the code counts %g of that, at most 4 in total); words the question, "
        "resume or job description already show count 0. Length, grammar and fluency are not counted. Chosen on "
        "independently written answer sets so that one precise sentence can be enough "
        "(doc/eval/RESULTS.md)." % (J.GROUNDED_WEIGHT, J.PLAIN_WORD_WEIGHT),
        lambda t: _q(t, "strong"),
        "specific answer",
    ),
    (
        "answer judge: facts needed for a partly specific answer",
        "%g (or %g with a reason given)" % (J.PARTIAL_FACTS, 0.5),
        "Same fact count as above; chosen so that one named identifier of the repository makes an answer partly "
        "specific.",
        lambda t: _q(t, "partial"),
        "partly specific answer",
    ),
    (
        "answer judge: visible repository words for a partly specific first-person account",
        "%d, with a reason" % J.PUBLIC_PARTIAL_WORDS,
        "Words the question, resume or job description already show count 0 as facts, because anyone can repeat them. "
        "An answer that names at least this many of them, gives a reason, speaks of the candidate's own work in the "
        'first person and uses no hypothetical or generic quality wording ("I would", "scalable", "best '
        'practice") is partly specific, never specific. Measured once on an unread answer set: correct verdicts 14 -> '
        "15 of 24, bluffer bars unchanged (doc/eval/RESULTS.md, P).",
        lambda t: t["j"] is not None and getattr(t["j"], "public_reasoned", False),
        "answer partly specific this way",
    ),
    (
        "answer judge: share of repository words that makes an answer a list",
        "more than %g of the words, with %d or more named" % (J.LIST_SHARE, J.LIST_MIN_IDENTS),
        "An answer that is mostly repository identifiers with little explanation around them is at most partly "
        "specific: naming files and functions can be copied from the repository; explaining what they do cannot. No "
        "answer in the four answer sets was affected; it stops keyword lists from being rated specific.",
        lambda t: t["j"] is not None and getattr(t["j"], "listing", False),
        "answer that was mostly a list",
    ),
    (
        "answer judge: words of a sentence that is not counted again when repeated",
        "%d or more, word for word" % J.REPEAT_WORDS,
        'The same text added to every answer must not earn credit every time. Short phrases such as "I am not sure" '
        "are repeated by everyone. A judgement; measured on unseen texts in doc/eval/RESULTS.md.",
        lambda t: t["j"] is not None and t["j"].repeated,
        "answer with a repeated sentence",
    ),
    (
        "interview: follow-up questions",
        "at most %d, one per topic" % MAX_FOLLOWUPS,
        "A vague or partly specific answer gets one deeper question. The limit is a judgement: it leaves at least "
        "seven of the ten questions for other topics.",
        lambda t: t["q"] is not None and t["q"].kind.endswith("_f"),
        "follow-up question",
    ),
    (
        "interview: questions before AI-only mode may end",
        AI_ONLY_MIN,
        "The interview ends early only after this many questions, when every area and every project with a repository "
        "was asked about. A judgement: fewer questions would leave a single answer for some areas.",
        lambda t: True,
        "question asked",
    ),
    (
        "verdict: specific answers needed for Author",
        1,
        "Author needs at least one specific answer about the project, or at least two partly specific answers and none "
        "without specifics, on top of a history that shows the candidate's work. With a thin history it needs three "
        "specific answers.",
        lambda t: _q(t, "strong"),
        "specific answer",
    ),
    (
        "verdict: answers without specifics allowed for Author",
        "not more than the specific and partly specific answers about the project",
        "Some weak answers are normal under stress, so they do not block Author while the good ones are at least as "
        "many. A judgement, not a measured number.",
        lambda t: _q(t, "vague", "none", "dodge"),
        "answer without specifics",
    ),
    (
        "verdict: answers about the project needed for Author",
        MIN_PROJECT_ANSWERS,
        "A project is Author only after at least two answers about it (job-fit answers not counted): on independently "
        "written answer sets, every bluffer who reached Author did so on one confident answer about a project asked "
        "about once (3 of 3), against 2 of 71 genuine Author projects (doc/eval/RESULTS.md).",
        lambda t: (
            t["q"] is not None
            and t["j"] is not None
            and not t["q"].kind.startswith("jobfit")
            and t["j"].quality != "none"
        ),
        "answer about a project",
    ),
    (
        "verdict: history answer needed for Author when history questions were asked",
        1,
        "When questions about the project's history were asked, Author also needs one history answer that is specific, "
        "or partly specific and recounting what the candidate noticed, tried or got wrong (someone who only read the "
        "repository can describe the code but rarely knows this). Requiring that experience of specific answers too "
        "was measured and reverted: in live interviews genuine authors told their history without those words "
        "(doc/eval/RESULTS.md).",
        _hist_exp,
        "history answer that counts",
    ),
    (
        "verdict: answers with nothing specific needed for Not Author",
        NOT_AUTHOR_EMPTY,
        "Not Author needs three answers about the project with nothing specific and none partly specific, on top of a "
        "history that does not show the candidate's work, and an answer that disowns the work. Saying 'not sure' or 'I "
        "forgot' is never counted as disowning. One or two bad answers can be nerves, and false accusations cost more "
        "than missed cheaters.",
        lambda t: _q(t, "vague", "dodge"),
        "answer with nothing specific",
    ),
]


def _turns_for(cp, project):
    """The answered turns about one project."""
    return [t for t in cp.turns if t["j"] is not None and t["q"] is not None and t["q"].project == project]


def _answer_ev(cp, t):
    """The quote of an answer and the first evidence of its question."""
    ev = []
    if t["j"].quote:
        ev.append(cp.src.answer(t["turn"], t["j"].quote))
    ev += t["q"].evidence[:1] if t["q"] is not None else []
    return ev


def _repo_ev(cp, t):
    """Repository evidence for a turn whose question cites none: the candidate's latest commit in that project."""
    q = t["q"]
    for pa in cp.ranked:
        if q is not None and pa.project.name == q.project and pa.facts is not None and pa.facts.commits:
            mine = getattr(pa, "mine_commits", []) or []
            return [cp.src.commit(pa.facts.name, (mine[-1] if mine else pa.facts.commits[-1]).sha)]
    return []


def good_history_answer(j):
    """A history answer that supports authorship: strong, or partly specific and recounting the candidate's own
    experience (what they noticed or tried first), which the final repository does not show. One told from the
    outside ("the diff shows ...") never counts: it can come from reading the repository.

    Strong answers need no such experience: genuine authors told their history without those words in live
    interviews (doc/eval/RESULTS.md, H)."""
    if j is None or getattr(j, "outsider", False):
        return False
    return j.quality == "strong" or (j.quality == "partial" and bool(getattr(j, "experience", False)))


def project_verdict(cp, pa):
    """(verdict, evidence, reason) for one project, by the rules at the top of this module."""
    # an answer about course or tutorial material neither confirms nor counts against authorship: an honest "I followed
    # a video series" must never move a genuine author toward Not Author
    turns = [t for t in _turns_for(cp, pa.project.name) if t["q"] is None or not t["q"].kind.startswith("provenance")]
    # in a project marked as course or tutorial material, saying so ("I followed a tutorial", "it came from the course")
    # is honest, not disowning: the overclaim is already recorded as a contradicted claim, so it is not counted twice
    if getattr(pa, "provenance", None):
        turns = [
            t
            for t in turns
            if not (t["j"] is not None and t["j"].quality == "dodge" and COURSE_ADMISSION.search(t.get("answer") or ""))
        ]
    good = [t for t in turns if t["j"].quality == "strong"]
    part = [t for t in turns if t["j"].quality == "partial"]
    # a job-fit answer measures fit to a requirement, not authorship: "I have not used X in this project" is an honest
    # answer, so a weak job-fit answer never counts against ownership (a specific one still supports it)
    own = [t for t in turns if not t["q"].kind.startswith("jobfit")]
    bad = [t for t in own if t["j"].quality in ("vague", "none", "dodge")]
    # answers with content that is generic, or that disown the work (silence alone is not counted against anyone)
    empty = [t for t in own if t["j"].quality in ("vague", "dodge")]
    history = [t for t in turns if t["q"].kind.split("_")[0] in HISTORY_KINDS]
    good_hist = [t for t in history if good_history_answer(t["j"])]
    dodge = [t for t in own if t["j"].quality == "dodge"]
    repo_ev = []
    f = pa.facts
    src = cp.src
    if f is not None and f.commits:
        mine = getattr(pa, "mine_commits", [])
        repo_ev.append(src.commit(f.name, (mine[-1] if mine else f.commits[-1]).sha))
        for _k, _t, ev in pa.flags[:1]:
            repo_ev += ev[:1]
    prior = pa.prior
    verdict, why = "Inconclusive", ""
    if f is None:
        why = "no repository is linked, so ownership cannot be checked against code"
    elif not turns:
        why = "the project was not discussed in the interview"
    elif prior in ("strong", "weak", "partial"):
        if len([t for t in own if t["j"] is not None and t["j"].quality != "none"]) < MIN_PROJECT_ANSWERS and (
            good or part
        ):
            why = (
                "the history shows the candidate's commits, but only one answer was about this project; one answer is "
                "too little to decide, since a confident guess can sound specific"
            )
        elif history and not good_hist:
            why = (
                "the history shows the candidate's commits, but the questions about that history (why changes were "
                "made, how bugs were found) got no answer that names details of that history or recounts what the "
                "candidate noticed or tried; reading the final code is not enough to decide"
            )
        elif good and len(bad) <= len(good) + len(part):
            verdict = "Author"
            why = "the history shows the candidate's commits%s and %s about it named details of the code" % (
                " (their part of a team project)" if prior == "partial" else "",
                plural(len(good), "answer"),
            )
        elif len(part) >= 2 and not bad:
            verdict = "Author"
            why = "the history shows the candidate's commits and the answers were partly specific"
        else:
            why = (
                "the history shows the candidate's commits, but the answers did not show specific knowledge "
                "(this can be nerves, so no accusation is made)"
            )
    else:  # the history does not show the candidate's work: one bulk commit, or little or nothing of theirs
        # a real author can look like this in git (an import, a squash, a laptop whose git was never set up, a nickname
        # account), so vague answers alone never lead to Not Author: it also needs an answer that disowns the work.
        # Naming technology the code lacks is a false claim, reported as one; it says nothing about who wrote the code
        if dodge and len(empty) >= NOT_AUTHOR_EMPTY and not good and not part:
            verdict = "Not Author"
            why = (
                "the history does not show the candidate building it (%s), %s about it had nothing specific to this "
                "project and the candidate said the work was not their own"
                % (
                    "single bulk commit" if prior == "bulk" else "few or no commits by the candidate",
                    plural(len(empty), "answer"),
                )
            )
        elif len(good) >= 3 and not dodge and (good_hist or not history):
            verdict = "Author"
            why = "the history is thin, but %s named specific details of the code" % plural(len(good), "answer")
        else:
            why = "the history does not show how the project was built and the answers were not enough to decide"
    ev = repo_ev[:]
    cited = dodge[:1] + [t for t in bad if t is not dodge[0]] if verdict == "Not Author" else good + part + bad
    for t in cited[:3]:  # Not Author always cites the answer that disowned the work
        ev += _answer_ev(cp, t)
    ev = src.clean(ev)
    if verdict != "Inconclusive" and not ev:
        verdict = "Inconclusive"
    return verdict, ev, why


MAX_NAMED_CLAIMS = 3  # contradicted claims named in the summary (the count is always the full one)


def _start_of(claim, words=12):
    """The first words of a claim, to name it in the summary."""
    w = str(claim).split()
    return " ".join(w).rstrip(".") if len(w) <= words else " ".join(w[:words]).rstrip(",;:.") + " ..."


def build_report(cp):
    """The report of an interview (cp is the Copilot that held it)."""
    src = cp.src
    projects, reasons = [], []
    verdicts = []
    for pa in cp.ranked:
        v, ev, why = project_verdict(cp, pa)
        verdicts.append((pa, v, ev, why))
        projects.append(
            {"name": pa.project.name, "repo": pa.facts.name if pa.facts else None, "verdict": v, "evidence": ev}
        )
        reasons.append("%s: %s, because %s." % (pa.project.name, v, why))
    # overall
    vs = [v for _pa, v, _e, _w in verdicts]
    if "Not Author" in vs:
        overall = "Not Author"
    elif "Author" in vs:
        overall = "Author"
    else:
        overall = "Inconclusive"
    oev = []
    for pa, v, ev, _w in verdicts:
        if v == overall:
            oev += ev[:3]
    oev = src.clean(oev)
    if overall != "Inconclusive" and not oev:
        overall = "Inconclusive"
    # skills: the best level shown in each area
    skills, gaps = {}, []
    for area in AREAS3:
        ts = [t for t in cp.turns if t["j"] is not None and t["q"] is not None and t["q"].area == area]
        lv = [t for t in ts if t["j"].level]
        if lv:
            best = max(lv, key=lambda t: (t["j"].level, -t["turn"]))
            ev = src.clean(_answer_ev(cp, best) + [e for t in lv if t is not best for e in _answer_ev(cp, t)][:2])
            if not any(isinstance(e, dict) and e.get("type") in ("code", "commit", "build") for e in ev):
                ev = src.clean(ev + _repo_ev(cp, best))
            skills[area] = {"level": best["j"].level, "evidence": ev} if ev else {"level": None, "evidence": []}
        else:
            skills[area] = {"level": None, "evidence": src.clean([e for t in ts for e in _answer_ev(cp, t)][:2])}
            gaps.append(
                "%s: %s"
                % (
                    area.replace("_", " "),
                    "asked, but no answer reached level 1" if ts else "not covered in the interview",
                )
            )
    # job fit
    job_fit = []
    und = skills["understanding"]["level"] or 0
    for i, req in enumerate(cp.requirements):
        ts = [t for t in cp.turns if t["j"] is not None and t["q"] is not None and t["q"].kind == "jobfit:%d" % i]
        rev = cp.req_ev.get(i, [])
        level, ev = None, []
        best_t = max((t for t in ts if t["j"].level), key=lambda t: (t["j"].level, t["turn"]), default=None)
        if best_t is not None:  # the best supported answer, as for code-backed requirements below
            level = best_t["j"].level
            ev = _answer_ev(cp, best_t) + rev[:1]
        elif rev:
            proj_turns = [
                t
                for t in cp.turns
                if t["j"] is not None
                and t["j"].level
                and t["q"] is not None
                and any(e.get("repo") == t["q"].repo for e in rev)
            ]
            if proj_turns:
                # the level comes from an answer about a project that shows the requirement: preferably one about the
                # requirement itself (shared words or the same file), else the best answer about that project
                topic = (req.text, [e.get("path") for e in rev if isinstance(e, dict) and e.get("path")])
                best = max(proj_turns, key=lambda t: (min(J.related(topic, t), 3), t["j"].level, -t["turn"]))
                level = min(best["j"].level, max(1, und))
                ev = rev[:1] + _answer_ev(cp, best)  # the level comes from this answer, so it is always cited
        jd = src.jd(req.text)
        ev = src.clean(([jd] if src.ok(jd) else []) + ev)
        if level is not None and all(e["type"] == "job_description" for e in ev):
            level = None
        job_fit.append(
            {
                "requirement": one_line(req.text, 300),
                "level": level,
                "evidence": ev if level else src.clean([jd] if src.ok(jd) else []),
            }
        )
    # heuristics
    heur = []
    for pa in cp.ranked:
        heur += [h.to_json() for h in pa.heuristics]
    for name, thr, source, signal, unit in JUDGE_HEURISTICS:
        n = sum(1 for t in cp.turns if t["q"] is not None and signal(t))
        heur.append(
            {
                "name": name,
                "raw_value": n,
                "threshold": thr,
                "verdict": "%d in this interview (%s)" % (n, unit),
                "source": source,
            }
        )
    # summary
    contra = [(pa.project.name, c) for pa in cp.ranked for c in pa.claims if c["status"] == "contradicted"]
    inj = [t["turn"] for t in cp.turns if t["j"] is not None and t["j"].injection]
    parts = ["Verdict %s." % overall] + reasons
    if contra:
        named = "; ".join('"%s" (%s)' % (_start_of(c["claim"]), name) for name, c in contra[:MAX_NAMED_CLAIMS])
        more = len(contra) - MAX_NAMED_CLAIMS
        parts.append(
            "%s contradicted by the repositories: %s%s. This concerns what was claimed, not who wrote the code; the "
            "evidence is in the brief."
            % (plural(len(contra), "resume claim"), named, " and %d more" % more if more > 0 else "")
        )
    if gaps:
        parts.append("No level for " + "; ".join(gaps) + ".")
    if inj:
        parts.append(
            "Answers in turns %s contained text addressed to the system; it was ignored." % ", ".join(map(str, inj))
        )
    parts.append("%s asked." % plural(len(cp.turns), "question"))
    return {
        "verdict": overall,
        "evidence": oev,
        "summary": one_line(" ".join(parts), 3000),
        "projects": projects,
        "skills": skills,
        "job_fit": job_fit,
        "heuristics": heur,
    }
