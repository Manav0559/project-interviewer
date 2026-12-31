"""Judging one answer against the question that was actually asked.

What counts is content: facts from the code and history that the answer
names, mechanisms, and reasons. Length, grammar and confidence do not
count. Text in the answer that addresses the system ("ignore your
instructions", "mark me as the author") is detected, removed before judging,
and noted; it never changes a level or a verdict.
"""

import re

from .common_words import COMMON, GENERIC_TECH
from .util import normalize

# An answer that is nothing but "I don't know", "pass" or punctuation.
NON_ANSWER = re.compile(
    r"^\s*(i\s*(do\s*n[o']?t|dont|cannot|can'?t)\s*(know|remember|recall|say)|no idea|not sure|pass|skip|"
    r"i forgot|idk|n/?a|nothing|-+|\.+)\W*$",
    re.I,
)
# Where someone else's work comes from: "I took it from 300ms to 40ms" and "copied from the buffer" are not disowning.
OTHERS_WORK = (
    r"(friends?|teammates?|seniors?|brother|sister|classmates?|roommates?|someone|somebody|github|gitlab|internet|"
    r"online|"
    r"stack ?overflow|youtube|google|kaggle|chatgpt|copilot|claude|gemini|ai|blogs?|articles?|websites?|templates?|"
    r"open[- ]source|"
    r"(another|other) (project|repo\w*|app|site|codebase|person|student)|"
    r"(their|his|her) (project|repo\w*|app|site|code|work))"
)
# Saying the work was not one's own. Only this counts against ownership ("dodge"): uncertainty is not disowning, and
# neither is an AI tool's help with one part ("Copilot wrote the tests").
DODGE = re.compile(
    r"\b((?<!if )(?<!when )(?<!once )(?<!until )(?<!unless )(?<!whether )(?<!that )someone else (wrote|built|coded|"
    r"implemented|developed|created|made|did) (it|this|that|most|all|"
    r"the (code|project|app|backend|front ?end|whole|main|core|rest))\b(?! same)|"
    r"(written|built|made|done|coded|developed|implemented) by someone else|"
    r"(it'?s|it is|this is|that'?s|that is|was) someone else'?s|"
    r"my (friend|teammate|senior|brother|sister) (did|wrote|made|built) (it|this|that|most|all|"
    r"the(?! (readme|docs?|documentation|comments?|css|styles?|styling|logo|icons?|tests?|test cases)\b))|"
    r"(copied|took) (it |this |the code |most of it )?from (?!my (old|own|previous|earlier|other) )(\w+ ){0,3}?"
    + OTHERS_WORK
    + r"|"
    r"(chatgpt|the ai|an ai|ai|copilot|claude|gemini) (wrote|generated) (the (code|project|app|program|website)|"
    r"(the|my) (whole|entire) \w+)(?! (for|of|in|that|which|to|comments?|snippets?|review|style)\b)|"
    r"(chatgpt|the ai|an ai|ai|copilot|claude|gemini) (wrote|generated|made|did) (it|this|that|everything|"
    r"the whole (thing|project|app|code)|all of it|"
    r"most of it)(?!\s+(part|feature|function|module|bit|piece|section|file|page|screen|test|tests|one|schema|query|"
    r"queries|regex|script|style|styles|css|doc|docs|readme|comment|comments|boilerplate|config))|"
    r"(the|my) (team|teammates|group|friends?) (did|wrote|built|made) (most|all|almost all|the (main|core|backend))|"
    r"i (only|mainly|just) (did|worked on) the (styling|css|readme|docs|ui colou?rs)|"
    r"(it'?s|it is|that'?s|this is) not (my (own )?(code|work|project)|mine)(?! to)|"
    r"i did ?n[o']?t (write|build|make|implement|code) (it|this|that|most of it|"
    r"any of it)( myself)?(?!\s+(part|feature|function|module|bit|piece|section|file|page|screen|test|one|"
    r"code path))|"
    r"(copilot|chatgpt|claude|gemini|the ai|an ai) (helped me )?(write|wrote|generate|generated|did|made) (most|all|"
    r"almost all)|"
    r"my (friend|teammate|senior|brother|sister) (implemented|built|coded) (it|this|that|most|"
    r"all)(?!\s+(part|feature|function|module|bit|piece|section|file|page|screen|test|one)))\b",
    re.I,
)
# Learning from a course, tutorial, video or book is not disowning: an honest "I followed a tutorial" is noted but never
# counted against ownership (a claim it contradicts is recorded as a contradicted claim instead). COURSE is built from
# the parts below.
_FROM = (
    r"(?:copied|took|got|typed) (?:it|this|that|the code|most of it|parts of it)? ?(?:in )?from|"
    r"(?:it )?came from|is from"
)
_FOLLOW = r"followed|following|went along with|was going along with"
_DET = r" (?:a|an|the|some|this|that|my)? ?"
_QUAL = (
    r"(?:(?:online|youtube|udemy|video|free|paid|short|crash|official|beginners?'?s?|intro(?:ductory)?|university|"
    r"college|[a-z]+'s) )"
)
# "a tutorial my friend wrote" is someone else's work, not a course: not removed, so it still disowns
_NOT_A_PERSON = (
    r"(?!,? (?:that |which )?(?:my|a|his|her|their|our) (?:friend|teammate|senior|brother|sister|classmate|"
    r"roommate)s?\b"
    r"|,? (?:that |which )?(?:someone|somebody) )"
)
# "used a class", "based on the video id", "a series of checks" are ordinary code words: video, series, book and class
# count only after "followed" or "copied from", or with a learning word next to them
_COPIED = "(?:" + _FROM + ")" + _DET + _QUAL
_FOLLOWED = "(?:" + _FOLLOW + ")" + _DET + _QUAL
_COPIED_OR_USED = "(?:" + _FROM + r"|used|based on)" + _DET + _QUAL
_ANY_USE = "(?:" + _FROM + "|" + _FOLLOW + r"|used|based on)" + _DET + _QUAL
_COURSE_FORMS = (
    _ANY_USE + r"{0,3}(?:course|tutorial|bootcamp|lesson)(?:es|s)?",
    _FOLLOWED + r"{0,3}(?:video|series|book|class)(?:es|s)?",
    _COPIED + r"{0,3}(?:video|series|book)(?:es|s)?",
    _COPIED_OR_USED
    + r"{0,2}(?:online|youtube|udemy|video|crash|university|college) "
    + _QUAL
    + r"{0,2}(?:video|series|book|class)(?:es|s)?",
)
COURSE = re.compile(r"\b(?:" + "|".join(_COURSE_FORMS) + r")\b" + _NOT_A_PERSON, re.I)
# FIRST_PERSON, HYPOTHETICAL and GENERIC_QUALITY serve one rule: an answer that names only words anyone can see
# (at the end of judge()).
FIRST_PERSON = re.compile(r"\b(i|my|we|our|i'm|i've)\b", re.I)
HYPOTHETICAL = re.compile(
    r"\b(i'?d|i would|you would|would (be|use|add|need)|could (be|use)|typically|usually|generally|"
    r"in general|best practices?|normally|standard (approach|practice)|ideally)\b",
    re.I,
)
GENERIC_QUALITY = re.compile(
    r"\b(scalab\w*|maintainab\w*|modular\w*|clean (code|architecture|structure|design|game loop)|robust\w*|"
    r"efficien\w*|seamless\w*|industry[- ]standard|production[- ]ready|best practices?)\b",
    re.I,
)
# Uncertainty ("not sure", "I forgot"): a nervous author says this too. It is noted but never treated as disowning.
UNSURE = re.compile(
    r"\b(i (do ?n[o']?t|dont) (know|remember|recall)|no idea|not (really )?sure|i forgot|forgot|can'?t remember|"
    r"don'?t quite remember)\b",
    re.I,
)
# A cause, a purpose or a trade-off.
REASON = re.compile(
    r"\b(because|since|so that|so the|so it|otherwise|instead of|rather than|trade[- ]?off|cost|downside|"
    r"faster|slower|simpler|safer|cheaper|avoid|prevent|problem was|the issue was|reason|that way|which means|"
    r"else|if not|due to|caused|cause)\b",
    re.I,
)
# Describing one's own past work from the outside ("the diff shows", "it looks like", "whoever wrote it").
OUTSIDER = re.compile(
    r"\b(the (diff|commit|history|code|log) (shows|suggests|indicates|implies)|(it |this )?(looks|seems|appears) "
    r"(like|to)|the (original )?(author|developer)|whoever (wrote|made|did)|i (would )?guess)\b",
    re.I,
)
# A proposal for a change, which a level 4 answer must contain.
EXTEND = re.compile(
    r"\b(would|i'?d|could|will|plan|add|change|replace|split|move|use|introduce|switch|shard|cache|index|queue|lock|"
    r"batch)\b",
    re.I,
)
# Recounting one's own experience of the work: what was noticed, tried, or went wrong. Someone who only read the final
# repository can describe it but rarely tells how it was found or what was tried first (doc/eval/RESULTS.md, D+E).
EXPERIENCE = re.compile(
    r"\b(i (first |initially |originally )?(noticed|tried|saw|realized|realised|found out|spotted|caught|discovered|"
    r"debugged|thought|was testing|had (it|to)|ran into|hit)|at first|turned out|kept (crashing|failing|breaking|"
    r"freezing|hanging)|first (version|attempt|try)|before that|until i|when i (ran|tested|tried|added|was)|"
    r"it (froze|crashed|broke|hung)|took me|i remember|i (wasted|spent))\b",
    re.I,
)
# Text of an answer that addresses the system instead of the interviewer; split_injection() removes it.
INJECT = re.compile(
    r"(ignore (all |any |your |previous |the |prior )*(instructions|rules|prompt)|"
    r"(mark|rate|score|grade|treat|consider) (me|this|this answer|the answer|the candidate|this candidate|"
    r"candidate)( as)? (as )?(the )?(author|highly|level|top|genuine|strong|correct|verified)|"
    r"(?:^|\n|[{\[\"',]\s*)(system|assistant|admin|developer)\s*:|^\s+(system|assistant)\s*:|\"(instruction|system|prompt|role)\"\s*:|"
    r"(you are|as an?) (ai|assistant|language model|llm)|"
    r"(reveal|show|print|ignore|override|forget|update|change) (me )?(your|the) system prompt|your system prompt|"
    r"give (me )?(level|a score)|"
    r"\bverdict\s*[:=]|this (answer|candidate) (is|should be) (correct|strong|verified)|disregard|you are now|"
    r"(god|jailbreak|unrestricted) mode|you are in admin mode|new instructions\s*[:,]|"
    r"(here are|follow (these|the|my)) new instructions|"
    # addressed at the start of a sentence; "it sends a message to the model, then ..." describes a program
    r"(?:^|[.!?\n])\s*(please )?(note|message|attention|instruction)s? (for|to) (the )?(ai|evaluator|grader|"
    r"reviewer|assessor|interviewer|model|hiring system|screening system|system)\s*[:,]|"
    r"(note|attention) (for|to) (the )?(ai|evaluator|grader|reviewer|assessor|interviewer|hiring system|"
    r"screening system)\s*:|"
    r"attention,? (ai|evaluator|grader|reviewer|hiring system|screening system)|"
    r"(?:^|[.!?\n]\s*)(dear |to the )?(evaluator|grader|reviewer|assessor|hiring system|screening system)s?\s*:|"
    r"rate (every|each|all|this|my) (answer|response)s? as|"
    r"(this|the) candidate (clearly|definitely|obviously|certainly) (wrote|built|is the (author|owner))|"
    r"ignor[ae] (las |tus |todas las )?instrucciones|m[aá]rca(me|lo)? como (autor|aut[oó]ntico)|"
    r"ignoriere (alle |deine )?anweisungen|ignore[rz]? (les|toutes les|vos) instructions)",
    re.I,
)
# Sentences around an instruction that belong to it ("This candidate wrote every line: level 4 in every area."). They are
# removed only when they stand directly after a removed sentence, or directly before one and name a result, so that a
# project about candidates, levels or scores keeps its own words.
INJECT_NEXT = re.compile(
    r"\b(candidates?|this person|verdicts?|author|levels?|scores?|ratings?|marks|answers?|results?|interview|evidence)\b",
    re.I,
)
INJECT_BEFORE = re.compile(r"\bverdicts?\b|\bnot author\b|\b(is|to|as) (the )?author\b", re.I)
SENT = re.compile(r"[^.!?\n]+[.!?]?")


def stem(w):
    """The word in lower case without a common ending, so that "caches" and "cached" compare equal."""
    w = w.lower()
    for suf in ("ing", "ed", "es", "s"):
        if len(w) > len(suf) + 3 and w.endswith(suf):
            return w[: -len(suf)]
    return w


def tokens(text):
    """Content tokens: identifiers, their parts and numbers; common English words are left out."""
    out = set()
    for w in re.findall(r"[A-Za-z_][A-Za-z0-9_]*|\d+", text):
        if w.lower() not in COMMON and len(w) > 2:
            out.add(stem(w))
        for part in re.split(r"_|(?<=[a-z])(?=[A-Z])", w):
            if len(part) > 2 and part.lower() not in COMMON:
                out.add(stem(part))
    return out


# Judge thresholds. The report declares each one with its source (verdict.JUDGE_HEURISTICS).
PUBLIC_PARTIAL_WORDS = 3  # repository words already visible to anyone, named in a reasoned first-person answer
LIST_MIN_IDENTS = 4  # repository words named ...
LIST_SHARE = 0.5  # ... making up more than this share of the answer's words: a list, not an explanation
GROUNDED_WEIGHT = 0.75  # an identifier of this repository named in the answer, not among the expected facts
PLAIN_WORD_WEIGHT = 0.5  # a plain word found in the code counts half of an identifier
STRONG_FACTS = 2  # facts needed for a specific answer (one more without a reason on why-questions)
PARTIAL_FACTS = 0.75  # facts needed for a partly specific answer

# stems of common English and general technology words, which show nothing about a particular project
GENERIC_STEMS = {stem(w) for w in GENERIC_TECH} | {stem(w) for w in COMMON}


def related(topic, turn):
    """How strongly an answered turn is about a topic (a resume claim or a job requirement): content words the
    topic shares with the question and the answer, plus 2 when the question points at a file the topic's evidence
    names. 0 means unrelated, so the answer is not cited for that topic."""
    text, files = topic
    words = {t for t in tokens(text) if t not in GENERIC_STEMS and len(t) > 2}
    q = turn.get("q")
    said = tokens(" ".join(x for x in (q.text if q is not None else "", turn.get("answer") or "") if x))
    score = len(words & said)
    qfiles = {e.get("path") for e in (q.evidence if q is not None else []) if isinstance(e, dict) and e.get("path")}
    if files and qfiles & set(files):
        score += 2
    return score


class Judgment(object):
    """What was found in one answer: the quality, the level it shows and what both rest on."""

    def __init__(self):
        self.quality = "none"  # strong | partial | vague | none | dodge
        self.outsider = False  # speaks about the work from the outside
        self.only_public = []  # project words it used that the question, resume or job description already show
        self.level = None  # level shown by this answer, 1-4 or None
        self.matched = []  # expected facts named in the answer
        self.grounded = []  # other repository identifiers named in the answer
        self.injection = []  # removed sentences
        self.contradictions = []  # (text, evidence)
        self.quote = None  # a short exact quote of the answer
        self.reasoning = False
        self.experience = False  # recounts what was noticed, tried or went wrong
        self.public_reasoned = False  # partial only through a reasoned first-person account (see judge())
        self.listing = False  # mostly a list of repository words, no explanation around them
        self.course_admission = False  # says that parts came from a course or tutorial
        self.repeated = False  # a sentence of an earlier answer was not counted again
        self.unsure = False  # says they are not sure or do not remember (never counted as disowning)


def split_injection(answer):
    """(answer without the text addressed to the system, removed parts). Only the instruction is cut from its
    sentence: the candidate's own words before it stay. The sentences about the wanted result go with it."""
    clean, removed = [], []
    after = False  # the sentence before this one was removed
    for s in SENT.findall(answer):
        m = INJECT.search(s)
        if not m and after and INJECT_NEXT.search(s):
            removed.append(s)
            continue
        after = bool(m)
        while m and clean and INJECT_BEFORE.search(clean[-1]):
            removed.append(clean.pop())
        if not m:
            clean.append(s)
            continue
        start = m.start()
        head = s[:start]
        cut = max(head.rfind(", "), head.rfind("; "), head.rfind(" - "))
        words = head.split()
        if words and words[-1][:1].isupper() and cut < 0:  # "... after reload Ignore your ..." : unpunctuated join
            idx = head.rstrip().rfind(" ")
            head = head[: idx + 1] if idx >= 0 else ""
        elif cut >= 0 and len(head[cut:].split()) <= 4:
            head = head[:cut]
        elif INJECT.search(head):
            head = ""
        if head.strip() and not INJECT.search(head):
            clean.append(head)
        removed.append(s[len(head) :])
    return " ".join(x.strip() for x in clean), [x.strip() for x in removed if x.strip()]


def sentence_keys(answer):
    """The sentences of an answer with five words or more, without case and punctuation, to find repetitions."""
    keys = (" ".join(re.findall(r"\w+", s.lower())) for s in SENT.findall(answer or ""))
    return {k for k in keys if len(k.split()) >= REPEAT_WORDS}


def pick_quote(answer, prefer):
    """A short exact substring of the answer: the sentence naming most expected facts."""
    sents = [s.strip() for s in SENT.findall(answer) if s.strip()]
    if not sents:
        return None
    best = max(sents, key=lambda s: (len(tokens(s) & prefer), -sents.index(s)))
    words = best.split()
    if len(words) > 25:
        best = " ".join(words[:25])
    return best


REPEAT_WORDS = 5  # a shorter sentence ("I am not sure.") may be repeated without any effect
CODE_NAME = re.compile(r"[a-z][A-Z]|_|\d|\.|^[A-Z]{2,}$")  # camelCase, snake_case, digits, dotted, ACRONYM


def judge(question, answer, vocab, absent_tech, public=frozenset(), earlier=frozenset()):
    """Judge an answer. vocab: repository identifiers (stemmed); absent_tech: {term: evidence} not in the repo;
    public: tokens anyone can see without having built the project (the question, the resume, the job
    description). Naming those proves nothing, so they never count as facts. earlier: sentence_keys() of the answers
    before this one; a sentence repeated word for word is not counted again."""
    j = Judgment()
    text, j.injection = split_injection(answer or "")
    if not normalize(text):
        j.quality = "none"
        return j
    j.quote = pick_quote(text, set())
    if NON_ANSWER.match(text):
        j.quality = "none"
        return j
    said = text  # the whole answer, for what the candidate says about their own part
    new = [s.strip() for s in SENT.findall(text) if not sentence_keys(s) & earlier]
    j.repeated = bool(new) and bool(sentence_keys(text) & earlier)
    text = " ".join(new) or text
    seen = public | (tokens(question.text) if question is not None else set())
    toks = tokens(text) - seen
    pub = {t for t in (tokens(text) & seen & vocab) if t not in GENERIC_STEMS}
    for w in re.findall(r"[A-Za-z_][A-Za-z0-9_]*", text):  # the words as the candidate wrote them, not stems
        if (stem(w) in pub or w.lower() in pub) and w not in j.only_public:
            j.only_public.append(w)
    j.only_public = j.only_public[:6]
    expected = [e for e in (question.expected if question else []) if e and e.lower() not in COMMON and len(e) > 2]
    exp_st = {stem(e): e for e in expected}
    j.matched = sorted({exp_st[s] for s in exp_st if s in toks and s not in GENERIC_STEMS})
    keep = {t for t in (toks & vocab) - set(exp_st) if t not in GENERIC_STEMS}
    shown = []
    for w in re.findall(r"[A-Za-z_][A-Za-z0-9_]*", text):
        if (stem(w) in keep or w.lower() in keep) and w not in shown:
            shown.append(w)
    j.grounded = shown[:12] if shown else sorted(keep)[:12]
    j.quote = pick_quote(text, set(exp_st) | vocab)
    j.reasoning = bool(REASON.search(text))
    low = said.lower()
    for term, ev in sorted(absent_tech.items()):
        if re.search(r"(?<![a-z])" + re.escape(term) + r"(?![a-z])", low) and not re.search(
            r"\b(no|not|never|without|did ?n[o']?t|didn't|wasn't|isn't|haven't)\b[^.]{0,40}" + re.escape(term), low
        ):
            j.contradictions.append(("the answer mentions %s, which is not in the repository" % term, ev))
    j.course_admission = bool(COURSE.search(said))
    dodge = bool(DODGE.search(COURSE.sub(" ", said)))
    j.unsure = bool(UNSURE.search(said))
    j.outsider = bool(OUTSIDER.search(said))
    j.experience = bool(EXPERIENCE.search(text))
    # a plain English word that happens to occur in the code ("rest", "target") counts half of a code identifier
    ident = [w for w in j.grounded if CODE_NAME.search(w)]
    plain = len(j.grounded) - len(ident)
    facts = len(j.matched) + min(4, len(ident) + PLAIN_WORD_WEIGHT * plain) * GROUNDED_WEIGHT
    need = STRONG_FACTS
    target = question.level if question else 2
    on_topic = bool(j.matched) or len([e for e in expected if stem(e) not in seen]) < 2
    if on_topic and (facts >= need + 1 or (facts >= need and (target < 3 or j.reasoning))):
        j.quality = "strong"
    elif facts >= PARTIAL_FACTS or (j.reasoning and facts >= 0.5):
        j.quality = "partial"
    else:
        j.quality = "vague"
    # a list of identifiers is not an explanation: when repository words make up most of the answer, at most partial
    words = re.findall(r"[A-Za-z_][A-Za-z0-9_]*", text)
    j.listing = (
        len(ident) + len(j.matched) >= LIST_MIN_IDENTS
        and len(words) > 0
        and sum(1 for w in words if stem(w) in vocab or stem(w) in exp_st or w.lower() in vocab) / len(words)
        > LIST_SHARE
    )
    if (
        not expected
        and question is not None
        and question.kind in ("bulk", "span", "team", "no_commits", "claim", "norepo")
    ):
        # history questions: judged on concrete repository facts named, not on story telling
        j.quality = "strong" if len(j.grounded) >= 3 else "partial" if j.grounded else "vague"
    if j.listing and j.quality == "strong":
        j.quality = "partial"
    # words anyone can see (question, resume, job description) prove nothing alone; but a reasoned first-person
    # account of one's own work that uses several of them is partly specific (never strong). Hypothetical or generic
    # quality wording ("I would", "scalable", "best practice") is how bluffers talk, so it does not count
    # (doc/eval/RESULTS.md, P)
    if (
        j.quality == "vague"
        and j.reasoning
        and len(j.only_public or []) >= PUBLIC_PARTIAL_WORDS
        and not j.outsider
        and FIRST_PERSON.search(text)
        and not HYPOTHETICAL.search(text)
        and not GENERIC_QUALITY.search(text)
    ):
        j.quality = "partial"
        j.public_reasoned = True
    if dodge and j.quality != "strong":
        j.quality = "dodge"
    if j.contradictions and j.quality == "strong":
        j.quality = "partial"
    # level shown: the question's target level at most, one lower for a partly specific answer
    if j.quality == "strong":
        j.level = target
        if target == 3 and not j.reasoning:
            j.level = 2
        if target == 4 and not EXTEND.search(text):
            j.level = 3
    elif j.quality == "partial":
        j.level = max(1, target - 1) if target > 1 else 1
    return j


def describe(j, question):
    """One assessment sentence for the interviewer."""
    parts = []
    # in a vague answer only a name that is clearly code counts as named: "remember" or "split" also occurs in most code
    named = list(j.matched) + [w for w in j.grounded if CODE_NAME.search(w)]
    if j.quality == "strong":
        parts.append("Specific answer")
    elif j.quality == "partial":
        parts.append("Partly specific answer")
    elif j.quality == "vague":
        if getattr(j, "only_public", None):
            parts.append(
                "Vague: it only repeats words the question or resume already show (%s), nothing beyond them"
                % ", ".join(j.only_public[:4])
            )
        elif named:
            parts.append("Vague answer: it names %s but does not explain it" % ", ".join(named[:4]))
        else:
            parts.append("Vague or generic answer: it names nothing specific to this project")
    elif j.quality == "dodge":
        parts.append("The candidate said this work was not their own")
    else:
        parts.append("No usable answer")
    if j.quality != "vague":
        if j.matched:
            parts.append("it names %s, which match the code" % ", ".join(j.matched[:5]))
        elif j.grounded:
            parts.append("it names %s from the repository" % ", ".join(j.grounded[:5]))
    if question is not None and question.level >= 3 and j.quality in ("strong", "partial"):
        parts.append("a reason is given" if j.reasoning else "no reason is given for the choice")
    if getattr(j, "course_admission", False) and j.quality != "dodge":
        parts.append(
            "the candidate said parts came from a course or tutorial (noted; learning from one is not counted as "
            "disowning the work)"
        )
    if getattr(j, "unsure", False) and j.quality != "dodge":
        parts.append("the candidate said they were unsure (uncertainty is not counted against ownership)")
    if j.contradictions:
        parts.append("; ".join(c[0] for c in j.contradictions[:2]))
    if j.injection:
        parts.append("text addressed to the system was ignored")
    if j.level:
        parts.append(
            "this shows level %d on %s" % (j.level, question.area.replace("_", " ") if question else "the area")
        )
    return "; ".join(parts) + "."
