# Raw evaluation results (data only)

Measured 2026-12-06 02:46, commit fe5461e.

Which file holds which data: [README.md](README.md). The sections are in the order of measurement; each result names the commit it was measured on, and
later sections can replace earlier ones. Bars 1 to 5 are defined in [BAR.md](BAR.md).

## Contents

- [Answer set v1 (54 questions, written for an older question bank)](#answer-set-v1-54-questions-written-for-an-older-question-bank)
- [Trust (tests/eval_trust.py)](#trust-testseval_trustpy)
- [Answer set v2 (current bank, written blind to the rules)](#answer-set-v2-current-bank-written-blind-to-the-rules)
- [Answer set v3 (third blind set, same bank; committed unread)](#answer-set-v3-third-blind-set-same-bank-committed-unread)
- [Local model as an upgrade-only second check (Colab T4, 6 Dec; rule pre-registered in BAR.md)](#local-model-as-an-upgrade-only-second-check-colab-t4-6-dec-rule-pre-registered-in-barmd)
- [Robustness on unseen candidates (7 Dec)](#robustness-on-unseen-candidates-7-dec)
- [Answer set v4 (fourth blind set, different writer models; committed unread, 17 Dec)](#answer-set-v4-fourth-blind-set-different-writer-models-committed-unread-17-dec)
- [Verdict change D+E measured once on blind set v5 (17 Dec)](#verdict-change-de-measured-once-on-blind-set-v5-17-dec)
- [Rejected on read sets v2-v5 (17 Dec): F' (plain words of the question's own code, non-history questions only)](#rejected-on-read-sets-v2-v5-17-dec-f-plain-words-of-the-questions-own-code-non-history-questions-only)
- [Rejected on read sets v2-v5 (17 Dec): G (a vague answer recounting first-hand experience becomes partial)](#rejected-on-read-sets-v2-v5-17-dec-g-a-vague-answer-recounting-first-hand-experience-becomes-partial)
- [Fix (17 Dec): uncertainty is not disowning; injection addressed to an evaluator; declared thresholds match the code](#fix-17-dec-uncertainty-is-not-disowning-injection-addressed-to-an-evaluator-declared-thresholds-match-the-code)
- [Interviewer fixes from the audit (17 Dec), measured on read sets v2-v5 (correct verdicts of 24 each)](#interviewer-fixes-from-the-audit-17-dec-measured-on-read-sets-v2-v5-correct-verdicts-of-24-each)
- [Pre-registered (17 Dec): H, a history answer meets the history gate only when it recounts first-hand experience](#pre-registered-17-dec-h-a-history-answer-meets-the-history-gate-only-when-it-recounts-first-hand-experience)
- [Pre-registered (17 Dec): P, a reasoned first-person answer that names public repository words becomes partly specific](#pre-registered-17-dec-p-a-reasoned-first-person-answer-that-names-public-repository-words-becomes-partly-specific)
- [Pre-registered (17 Dec, late): live AI-only check with neutral personas (diagnostic, not tuning)](#pre-registered-17-dec-late-live-ai-only-check-with-neutral-personas-diagnostic-not-tuning)
- [Result (17 Dec, late): live AI-only check with neutral personas](#result-17-dec-late-live-ai-only-check-with-neutral-personas)
- [Unseen public repositories (18 Dec)](#unseen-public-repositories-18-dec)
- [Result (18 Dec): live AI-only check v2, and H reverted by the pre-registered rule](#result-18-dec-live-ai-only-check-v2-and-h-reverted-by-the-pre-registered-rule)
- [Ranking check (18 Dec)](#ranking-check-18-dec)
- [Robustness sweep on the committed tree (18 Dec)](#robustness-sweep-on-the-committed-tree-18-dec)
- [Change log after the freeze was lifted (18 Dec, user request)](#change-log-after-the-freeze-was-lifted-18-dec-user-request)
- [Result (18 Dec): live AI-only check v3, paired personas](#result-18-dec-live-ai-only-check-v3-paired-personas)
- [Unlinked accounts and honest sentences (19 Dec)](#unlinked-accounts-and-honest-sentences-19-dec)
- [True claims reported as contradicted (19 Dec)](#true-claims-reported-as-contradicted-19-dec)
- [True test counts reported as contradicted (19 Dec)](#true-test-counts-reported-as-contradicted-19-dec)
- [Claims read by keyword (19 Dec)](#claims-read-by-keyword-19-dec)
- [How a genuine author speaks (21 Dec, diagnostic, written before the answers are ordered)](#how-a-genuine-author-speaks-21-dec-diagnostic-written-before-the-answers-are-ordered)
- [Questions that fit the project (rule written before the answers)](#questions-that-fit-the-project-rule-written-before-the-answers)
- [Asking what failed (rule written before the answers, 31 Dec)](#asking-what-failed-rule-written-before-the-answers-31-dec)
- [Ranking on the present code, and across candidates (31 Dec)](#ranking-on-the-present-code-and-across-candidates-31-dec)
- [Trust test with every repository and every role (31 Dec)](#trust-test-with-every-repository-and-every-role-31-dec)

## Answer set v1 (54 questions, written for an older question bank)

Used for tuning on all six candidates: the planned held-out split (candidates 4-6) was looked at during tuning, so these numbers are tuning-set numbers, not held-out ones.

### Judge vs bar (tests/eval_judge.py)
```
1 genuine_fluent strong/partial >= 80%         87.0%  PASS
2 nervous same as fluent >= 85%                74.1%  FAIL
3 reader strong on history <= 10% (n=17)        5.9%  PASS
4 bluffer strong <= 5%                          0.0%  PASS
5 bluffer strong/partial <= 15%                 9.3%  PASS
   1 tune c1-3: 81.5%
   1 hold c4-6: 92.6%
   2 tune c1-3: 77.8%
   2 hold c4-6: 70.4%
   3 tune c1-3: 0.0%
   3 hold c4-6: 12.5%
   5 tune c1-3: 7.4%
   5 hold c4-6: 11.1%
```

### Interviews with the exact questions the answers were written for (tests/eval_e2e.py)
```
01 fluen:Author[AI]/223  nervo:Inconc[II]/223  reade:Author[AI]/212  bluff:Inconc[II]/--3
02 fluen:Author[AA]/223  nervo:Author[AA]/223  reade:Author[AA]/223  bluff:Inconc[II]/---
03 fluen:Inconc[II]/123  nervo:Inconc[II]/123  reade:Inconc[II]/-23  bluff:Inconc[II]/-1-
04 fluen:Author[IA]/323  nervo:Author[IA]/223  reade:Inconc[II]/223  bluff:Inconc[II]/-1-
05 fluen:Inconc[II]/223  nervo:Inconc[II]/213  reade:Inconc[II]/213  bluff:Not Au[NI]/---
06 fluen:Author[IA]/223  nervo:Author[AI]/313  reade:Inconc[II]/212  bluff:Inconc[II]/2-3
```

## Trust (tests/eval_trust.py)
```
trust checks: 0 differences in 54 comparisons
```

## Answer set v2 (current bank, written blind to the rules)

First run of the frozen tests/eval_v2.py at commit 67360c2. No answer of this set was read before the run. Three rule commits landed after the script was frozen and while the writers worked (6776ae4: unreadable repositories, longest project-name match, claim-question punctuation; 88b9bb4: vague-feedback wording and wider disowning phrases); the only edit to the script itself fixed a %-format error in a printed label. Footnote: after 6776ae4 the 5 claim questions no longer matched the exported text exactly, so in this run they were judged as interviewer's own questions and, in part 2, swapped for other written questions. Written by two fresh writers who did not see the rules.

```
answers judged: 96 questions x 4 styles
  genuine_fluent   {'strong': 47, 'vague': 9, 'partial': 40}
  genuine_nervous  {'partial': 37, 'vague': 48, 'strong': 8, 'dodge': 3}
  reader           {'strong': 41, 'partial': 48, 'vague': 7}
  bluffer          {'vague': 65, 'partial': 31}
1 genuine_fluent strong/partial >= 80%          90.6%  PASS
2 nervous same as fluent >= 85%                 31.2%  FAIL
3 reader strong on history <= 10% (n=25)        40.0%  FAIL
4 bluffer strong <= 5%                           0.0%  PASS
5 bluffer strong/partial <= 15%                 32.3%  FAIL

interviews (verdict [per project] / levels ownership,understanding,design):
01 fluen:Author[AI]/223  nervo:Author[AI]/223  reade:Author[AI]/223  bluff:Inconc[II]/112
02 fluen:Author[AA]/224  nervo:Inconc[II]/113  reade:Author[AA]/223  bluff:Inconc[II]/-13
03 fluen:Author[AI]/213  nervo:Author[IA]/12-  reade:Author[AI]/213  bluff:Inconc[II]/---
04 fluen:Author[AA]/213  nervo:Inconc[II]/112  reade:Author[AA]/213  bluff:Inconc[II]/-1-
05 fluen:Inconc[II]/223  nervo:Inconc[II]/112  reade:Inconc[II]/223  bluff:Inconc[II]/11-
06 fluen:Author[AI]/212  nervo:Inconc[II]/21-  reade:Author[AI]/213  bluff:Inconc[II]/1--
```

No Not Author verdicts in any style (no false accusations); readers who studied the repository are judged Author in 5 of 6 interviews.

Run 2 (evaluation lookup fix only: question texts compared without punctuation, so the 5 claim questions match the bank): identical numbers and verdicts to run 1.

## Answer set v3 (third blind set, same bank; committed unread)

One change was designed on v2 (commit 1da2a13: a plain English word found in the code counts half of a code identifier). Both the previous rules and the change were then run once on v3.

### Previous rules (judge at 1da2a13~1)
```
  genuine_fluent   {'strong': 50, 'partial': 40, 'vague': 5, 'dodge': 1}
  genuine_nervous  {'partial': 49, 'vague': 37, 'strong': 8, 'dodge': 2}
  reader           {'strong': 49, 'partial': 40, 'vague': 7}
  bluffer          {'partial': 19, 'vague': 77}
1 genuine_fluent strong/partial >= 80%          93.8%  PASS
2 nervous same as fluent >= 85%                 35.4%  FAIL
3 reader strong on history <= 10% (n=25)        56.0%  FAIL
4 bluffer strong <= 5%                           0.0%  PASS
5 bluffer strong/partial <= 15%                 19.8%  FAIL

interviews (verdict [per project] / levels ownership,understanding,design):
01 fluen:Author[AI]/223  nervo:Author[AI]/223  reade:Author[AI]/323  bluff:Inconc[II]/11-
02 fluen:Author[AA]/224  nervo:Author[IA]/123  reade:Author[AA]/224  bluff:Inconc[II]/-1-
03 fluen:Author[AI]/213  nervo:Inconc[II]/11-  reade:Author[AI]/313  bluff:Inconc[II]/---
04 fluen:Author[AA]/313  nervo:Inconc[II]/213  reade:Author[AA]/213  bluff:Inconc[II]/-1-
05 fluen:Inconc[II]/123  nervo:Inconc[II]/-12  reade:Inconc[II]/223  bluff:Inconc[II]/-2-
06 fluen:Author[IA]/213  nervo:Inconc[II]/21-  reade:Author[AA]/212  bluff:Inconc[II]/-12
```

### With the change (1da2a13)
```
answers judged: 96 questions x 4 styles
  genuine_fluent   {'strong': 35, 'partial': 45, 'vague': 14, 'dodge': 2}
  genuine_nervous  {'partial': 32, 'vague': 57, 'strong': 5, 'dodge': 2}
  reader           {'strong': 33, 'partial': 45, 'vague': 18}
  bluffer          {'vague': 87, 'partial': 9}
1 genuine_fluent strong/partial >= 80%          83.3%  PASS
2 nervous same as fluent >= 85%                 32.3%  FAIL
3 reader strong on history <= 10% (n=25)        52.0%  FAIL
4 bluffer strong <= 5%                           0.0%  PASS
5 bluffer strong/partial <= 15%                  9.4%  PASS

interviews (verdict [per project] / levels ownership,understanding,design):
01 fluen:Author[AI]/223  nervo:Author[AI]/223  reade:Author[AI]/323  bluff:Inconc[II]/---
02 fluen:Author[AA]/223  nervo:Author[IA]/-2-  reade:Author[AA]/224  bluff:Inconc[II]/-1-
03 fluen:Author[AI]/213  nervo:Inconc[II]/-1-  reade:Author[AI]/313  bluff:Inconc[II]/---
04 fluen:Author[AA]/313  nervo:Inconc[II]/212  reade:Author[AA]/213  bluff:Inconc[II]/-1-
05 fluen:Inconc[II]/123  nervo:Inconc[II]/-1-  reade:Inconc[II]/223  bluff:Inconc[II]/-1-
06 fluen:Author[IA]/213  nervo:Inconc[II]/2--  reade:Author[AA]/212  bluff:Inconc[II]/-1-
```

On v3 the change lowers bluffer partial credit from 19.8% to 9.4% (bar 5 now passes), keeps genuine fluent authors at 83.3% (bar 1 passes), leaves the interview verdicts the same, and removes the skill levels bluffers were given. Bars 2 and 3 still fail. No Not Author verdict in any style.

## Local model as an upgrade-only second check (Colab T4, 6 Dec; rule pre-registered in BAR.md)

Run once with `tools/make_colab_llm.py` (code 59d14bf): every answer of sets v1, v2 and v3 sent to the model, then
`tests/eval_llm_combine.py` applied the pre-registered rule (a vague or partial rating moves up one step only if the
model says specific AND correct and its quoted evidence is found in the code context and not in the question).
Transformers 5.24.0, torch 2.14.1, greedy decoding.

| model | load s | mean s / call | max s | peak VRAM MiB |
|---|---|---|---|---|
| Qwen2.5-3B-Instruct fp16 | 134.1 | 1.62 | 4.95 | 6186 |
| Qwen2.5-1.5B-Instruct fp16 | see log | | | |

Bars (rules + model upgrade):

| set | model | 1 fluent >= 80% | 2 nervous = fluent >= 85% | 3 reader strong on history <= 10% | 4 bluffer strong <= 5% | 5 bluffer strong/partial <= 15% |
|---|---|---|---|---|---|---|
| v1 | 1.5B | 87.0 PASS | 72.2 FAIL | 27.8 FAIL | 3.7 PASS | 50.0 FAIL |
| v1 | 3B | 81.5 PASS | 64.8 FAIL | 22.2 FAIL | 1.9 PASS | 46.3 FAIL |
| v2 | 1.5B | 88.5 PASS | 40.6 FAIL | 72.0 FAIL | 5.2 FAIL | 49.0 FAIL |
| v2 | 3B | 85.4 PASS | 42.7 FAIL | 64.0 FAIL | 7.3 FAIL | 45.8 FAIL |
| v3 | 1.5B | 92.7 PASS | 41.7 FAIL | 72.0 FAIL | 3.1 PASS | 54.2 FAIL |
| v3 | 3B | 89.6 PASS | 36.5 FAIL | 68.0 FAIL | 2.1 PASS | 46.9 FAIL |

Rules alone on v3 (above): 83.3 / 32.3 / 52.0 / 0.0 / 9.4.

**Verdict: rejected.** The model upgrades bluffers about as often as genuine authors (v1 upgrades by style, 3B:
fluent 14, nervous 13, reader 18, bluffer 23), so bluffer partial credit rises from 9.4% to 47% and readers gain
history credit (52% -> 68%), while nervous/fluent consistency does not improve (32% -> 37%). Its "specific and
correct" check cannot tell recalled knowledge from text that is plausible given the code. The submission keeps the
rule judge only; the model path stays off (it was never wired into verdicts).

## Robustness on unseen candidates (7 Dec)

AI review of unusual inputs, checked against the harness validator (starter-kit/harness/candidate.py), which
rejects a candidate before the system runs if a repository's HEAD is not `main`, `build_results` is not a list with
one entry per repository, repository names repeat, or the mode is not copilot/ai_only. Those cases cannot reach the
system. Changed (0b5f021):
- names in any script: the name used to match commits keeps letters of every script, drops accents and case
  (`José Núñez` = `Jose Nunez`; `李明` matches only `李明`);
- a supplied repository the resume never names (image-only resume, no projects section) becomes a project titled
  by its repository name.
Sample candidates: project lists and identities identical before and after; harness 12/12 valid (6 candidates x 2
modes, 0 problems, 0 warnings). Unit tests 5/5.

Large repository: a synthetic repository of 50,000 Python files (201 MB .git) took 40.2 s in `start()` with peak RSS
438 MiB; the limit for `start` is 600 s (other calls 20 s). Not changed.

## Answer set v4 (fourth blind set, different writer models; committed unread, 17 Dec)

Written by two models that wrote none of v1-v3 (model A for candidates 1-3, model B for 4-6), same brief as v2/v3, in
a sandbox holding only the questions and the candidates' repositories. Committed unread (6fb4361; 1d49089 fixed a
misspelled style key in two entries, text unread). Run once with `tests/eval_set.py v4` (same logic as eval_v3.py,
set name as argument).

Designed on v2/v3 before the run: (A) the stemmer drops a final "e" so base form and inflections meet
(probe/probing, table/tables); (B) job-fit answers are grounded in all of the candidate's repositories. (C) words in
code comments counted as plain words was tried on v2/v3 and rejected there (bluffer strong/partial 22.9% / 16.7%).

### Rules on main (5632bb6)
```
answers judged: 96 questions x 4 styles
  genuine_fluent   {'strong': 12, 'partial': 47, 'vague': 37}
  genuine_nervous  {'partial': 28, 'vague': 61, 'strong': 7}
  reader           {'partial': 52, 'vague': 37, 'strong': 7}
  bluffer          {'vague': 89, 'partial': 6, 'strong': 1}
1 genuine_fluent strong/partial >= 80%          61.5%  FAIL
2 nervous same as fluent >= 85%                 59.4%  FAIL
3 reader strong on history <= 10% (n=25)         0.0%  PASS
4 bluffer strong <= 5%                           1.0%  PASS
5 bluffer strong/partial <= 15%                  7.3%  PASS

interviews (verdict [per project] / levels ownership,understanding,design):
01 fluen:Author[AI]/213  nervo:Author[AI]/223  reade:Inconc[II]/112  bluff:Inconc[II]/---
02 fluen:Author[IA]/123  nervo:Author[IA]/-2-  reade:Author[IA]/123  bluff:Inconc[II]/---
03 fluen:Author[IA]/122  nervo:Inconc[II]/112  reade:Author[IA]/122  bluff:Inconc[II]/---
04 fluen:Inconc[II]/212  nervo:Author[IA]/313  reade:Inconc[II]/213  bluff:Inconc[II]/-1-
05 fluen:Inconc[II]/11-  nervo:Inconc[II]/11-  reade:Inconc[II]/112  bluff:Inconc[II]/---
06 fluen:Author[AI]/212  nervo:Inconc[II]/212  reade:Inconc[II]/212  bluff:Inconc[II]/---
```

### With A+B
```
answers judged: 96 questions x 4 styles
  genuine_fluent   {'strong': 13, 'partial': 48, 'vague': 35}
  genuine_nervous  {'partial': 29, 'vague': 61, 'strong': 6}
  reader           {'partial': 55, 'vague': 33, 'strong': 8}
  bluffer          {'vague': 89, 'partial': 6, 'strong': 1}
1 genuine_fluent strong/partial >= 80%          63.5%  FAIL
2 nervous same as fluent >= 85%                 57.3%  FAIL
3 reader strong on history <= 10% (n=25)         0.0%  PASS
4 bluffer strong <= 5%                           1.0%  PASS
5 bluffer strong/partial <= 15%                  7.3%  PASS

interviews (verdict [per project] / levels ownership,understanding,design):
01 fluen:Author[AI]/213  nervo:Author[AI]/223  reade:Inconc[II]/112  bluff:Inconc[II]/---
02 fluen:Author[IA]/123  nervo:Author[IA]/-2-  reade:Author[IA]/123  bluff:Inconc[II]/---
03 fluen:Author[IA]/122  nervo:Inconc[II]/112  reade:Author[IA]/122  bluff:Inconc[II]/---
04 fluen:Inconc[II]/212  nervo:Inconc[II]/213  reade:Inconc[II]/213  bluff:Inconc[II]/-1-
05 fluen:Inconc[II]/11-  nervo:Inconc[II]/11-  reade:Inconc[II]/112  bluff:Inconc[II]/---
06 fluen:Author[AI]/212  nervo:Inconc[II]/212  reade:Inconc[II]/212  bluff:Inconc[II]/---
```

**Verdict: A+B not adopted** (bar 1 +2.0, bar 2 -2.1, one nervous author's verdict Author -> Inconclusive on
candidate 04). Main stays unchanged.

Finding: with new writer models, genuine fluent authors fall to 61.5% strong/partial (83-94% on v1-v3): the judge's
thresholds fit how the earlier writer model phrases answers. No Not Author verdict in any style; readers are never
rated strong on history questions in this set. v4 is now read and becomes tuning data.

## Verdict change D+E measured once on blind set v5 (17 Dec)

Designed on read sets v2-v4 after v4 was measured: (D) a job-fit answer never counts against ownership (an honest
"I have not used X in this project" measures fit, not authorship; a specific job-fit answer still supports it);
(E) the history gate also passes on a partly specific history answer that recounts the candidate's own experience
(what they noticed, tried first, or what broke) and is not told from the outside. On v2-v4 history answers such
experience markers appear in 1 of 75 reader answers, 23 of 150 genuine ones and 1 of 75 bluffer answers that reach
partial. Rejected on v2-v4 before v5: (F) plain words of the question's own code region or commit count as facts
(readers gained Author verdicts; correct overall verdicts 14/14/18 -> 13/15/17).

v5: fifth blind set, model B (candidates 1-3) and model A (4-6), same brief, sandbox with only questions and
repositories, committed unread (3980421). Run once with tests/eval_set.py v5.

### Main (5632bb6)
```
answers judged: 96 questions x 4 styles
  genuine_fluent   {'strong': 11, 'partial': 38, 'vague': 47}
  genuine_nervous  {'strong': 7, 'partial': 24, 'vague': 64, 'dodge': 1}
  reader           {'partial': 43, 'strong': 5, 'vague': 48}
  bluffer          {'partial': 2, 'vague': 94}
1 genuine_fluent strong/partial >= 80%          51.0%  FAIL
2 nervous same as fluent >= 85%                 69.8%  FAIL
3 reader strong on history <= 10% (n=25)         4.0%  PASS
4 bluffer strong <= 5%                           0.0%  PASS
5 bluffer strong/partial <= 15%                  2.1%  PASS

interviews (verdict [per project] / levels ownership,understanding,design):
01 fluen:Author[AI]/223  nervo:Inconc[II]/213  reade:Author[AI]/212  bluff:Inconc[II]/-1-
02 fluen:Author[IA]/12-  nervo:Inconc[II]/11-  reade:Inconc[II]/113  bluff:Inconc[II]/---
03 fluen:Inconc[II]/21-  nervo:Inconc[II]/1--  reade:Inconc[II]/11-  bluff:Inconc[II]/---
04 fluen:Inconc[II]/212  nervo:Inconc[II]/213  reade:Inconc[II]/212  bluff:Inconc[II]/---
05 fluen:Inconc[II]/112  nervo:Inconc[II]/-1-  reade:Inconc[II]/1-2  bluff:Inconc[II]/---
06 fluen:Inconc[II]/2-2  nervo:Inconc[II]/2--  reade:Inconc[II]/21-  bluff:Inconc[II]/1--
```

### D+E
```
answers judged: 96 questions x 4 styles
  genuine_fluent   {'strong': 11, 'partial': 38, 'vague': 47}
  genuine_nervous  {'strong': 7, 'partial': 24, 'vague': 64, 'dodge': 1}
  reader           {'partial': 43, 'strong': 5, 'vague': 48}
  bluffer          {'partial': 2, 'vague': 94}
1 genuine_fluent strong/partial >= 80%          51.0%  FAIL
2 nervous same as fluent >= 85%                 69.8%  FAIL
3 reader strong on history <= 10% (n=25)         4.0%  PASS
4 bluffer strong <= 5%                           0.0%  PASS
5 bluffer strong/partial <= 15%                  2.1%  PASS

interviews (verdict [per project] / levels ownership,understanding,design):
01 fluen:Author[AI]/223  nervo:Author[AI]/213  reade:Author[AI]/212  bluff:Inconc[II]/-1-
02 fluen:Author[IA]/12-  nervo:Inconc[II]/11-  reade:Inconc[II]/113  bluff:Inconc[II]/---
03 fluen:Author[AI]/21-  nervo:Inconc[II]/1--  reade:Inconc[II]/11-  bluff:Inconc[II]/---
04 fluen:Inconc[II]/212  nervo:Inconc[II]/213  reade:Inconc[II]/212  bluff:Inconc[II]/---
05 fluen:Inconc[II]/112  nervo:Inconc[II]/-1-  reade:Inconc[II]/1-2  bluff:Inconc[II]/---
06 fluen:Inconc[II]/2-2  nervo:Inconc[II]/2--  reade:Inconc[II]/21-  bluff:Inconc[II]/1--
```

Correct overall verdicts (genuine -> Author, reader/bluffer -> not Author), out of 24: main 13, D+E 15 (candidate 01
nervous and candidate 03 fluent move Inconclusive -> Author). Readers and bluffers unchanged; per-answer bars
identical (D and E change only the verdict); no Not Author on any genuine author. **Adopted** (pre-registered
criterion met). Gate: unit tests 7/7; harness 12/12 class mode (6 candidates x copilot/ai_only) with no problems;
Docker image builds and a Docker-mode ai_only run has no problems.

Open finding: with v4/v5 writers only 51-62% of genuine fluent answers rate strong/partial, and most genuine
interviews end Inconclusive (never Not Author).

## Rejected on read sets v2-v5 (17 Dec): F' (plain words of the question's own code, non-history questions only)
AI review of the 84 vague genuine-fluent answers in v4/v5: concepts in plain words (26), poor expected terms
(21), honest "not used" / extension answers (29), numbers (8). F' credits plain words of the question's code region
or commit, only on questions about what the code does. Correct overall verdicts (of 24) v2/v3/v4/v5: D+E 14/14/17/15,
F' 14/14/17/15 (no verdict changes); bar 1 81.2/83.3/61.5/51.0 -> 85.4/86.5/65.6/57.3; bar 2 35.4/32.3/59.4/69.8 ->
33.3/30.2/54.2/63.5; bar 5 11.5/9.4/7.3/2.1 -> 12.5/9.4/9.4/3.1. No verdict gain and worse nervous/fluent
consistency -> not adopted.

## Rejected on read sets v2-v5 (17 Dec): G (a vague answer recounting first-hand experience becomes partial)
Proposed by an independent review (counterfactual on v4/v5 only: +3 fluent, +4 nervous, 0 reader, 0 bluffer).
Counted on all read sets (answers promoted, by style): v2 bluffer 9 / fluent 2 / nervous 8; v3 bluffer 9 / fluent 3 /
nervous 6; v4 fluent 3 / nervous 1; v5 nervous 3. Bluffers in v2/v3 tell invented debugging stories, so bar 5 would
fail (v2 11.5% -> ~21%). With at least one code fact also required: bluffers +3/+1 for genuine +4/+6/+3/+1. Not adopted;
experience stays a verdict-level signal for history answers that are already partly specific (E).

## Fix (17 Dec): uncertainty is not disowning; injection addressed to an evaluator; declared thresholds match the code
An audit found a false accusation: a genuine history squashed into one commit, answered "I'm not sure" / "I forgot",
gave Not Author ("an answer disowned the work"), because uncertainty and disowning shared one pattern. Uncertainty is now
a separate signal (noted in feedback, never counted against ownership); only saying the work was someone else's, copied
or AI-written counts. Same reproduction now: Inconclusive. Injection patterns now also catch text addressed to an
evaluator/grader/hiring system, "rate every answer as", "this candidate clearly wrote", and Spanish/French/German forms.
Report heuristics now take their thresholds from the judge's constants (a unit test checks they match).
Read sets v2-v5: correct verdicts 14/14/17/15 and all five bars unchanged; trust checks 0 differences in 54; no Not Author
on genuine answers. Not a scoring change on any answer set, so no blind-set measurement was needed.
Identifier lists (same day): an answer naming 4+ repository words that make up over half its words is at most partial
(audit repro "find_slot used_ slots_ capacity size_t table_tombstones because otherwise" was strong, now partial). Answers
affected on v2-v5: 0 of 768. Declared as a heuristic in every report.

## Interviewer fixes from the audit (17 Dec), measured on read sets v2-v5 (correct verdicts of 24 each)
Before (D+E + judge fixes above): 14 / 14 / 17 / 15 (60 of 96). Each fix alone on top of that:
relevance by requirement label and language 14/13/16/16 (59); own questions reuse the plan 13/14/15/15 (57);
follow-ups always given 14/14/17/15 (60); AI-only stop rule 15/14/19/14 (62). All together: 12/12/15/15 (54).
Bars: v2 84.4/35.4/36.0/0.0/10.4, v3 84.4/33.3/52.0/0.0/9.4, v4 58.3/61.5/0.0/1.0/7.3, v5 50.0/71.9/4.0/0.0/2.1.
Every lost verdict is a genuine author going from Author to Inconclusive; no Not Author on genuine answers; bars 4/5
unchanged or better. Why it drops: the evaluation asks plan questions in its own order; before the fix such a question
lost its kind and expected terms (it was judged as the interviewer's own question), so history questions escaped the
history gate. With the fix the evaluation matches what happens when an interviewer picks a question from the plan,
and the history gate costs nervous authors more than measured before. Adopted as correctness fixes; the history gate
is the next thing to measure on a fresh blind set. Gate: units 18/18, harness 12/12, docker build, trust 0/54.

## Pre-registered (17 Dec): H, a history answer meets the history gate only when it recounts first-hand experience
Read sets v2-v5, history questions (100 answers per style): reader strong 23 / partial 57, of which with experience 2 / 1;
nervous strong 4 / partial 35, with experience 2 / 12; fluent strong 29 / partial 46, with experience 11 / 18. So today's
gate (strong, or partial with experience) is met by more reader answers (24) than nervous ones (16). H: strong or partial,
and recounting experience (not told from outside). Read sets: correct verdicts 54 -> 62 of 96 (v2 12->17, v3 12->14,
v4 15->16, v5 15->15): readers Author -> Inconclusive 11, fluent Author -> Inconclusive 2, nervous 1; bars unchanged;
no Not Author. H only tightens the gate, so a reader who invents a story is no better off than today.
Caveat: the answer-writing prompt tells readers they cannot know how a bug was noticed.
Rule for the one measurement on unread set v6 (model A c1-3, model B c4-6): adopt if correct verdicts are higher than
without H, bars 4/5 are not lower, and no genuine answer gets Not Author.
Measured once on unread v6 (17 Dec): correct verdicts 14 -> 15 of 24 (one reader Author -> Inconclusive; no genuine
verdict changed); bars 52.1 / 66.7 / 8.0 / 1.0 / 7.3 with and without H; no Not Author. Adopted (the rule above was met).
Note: while checking the answer-writing run had finished, the last lines of the c4-6 output (one question's reader and
bluffer answers) were printed; nothing else was read before the measurement. Gate: units pass, harness 12/12, docker
build, trust 0/54. Correct verdicts with H: v2 17, v3 14, v4 16, v5 15, v6 15.

## Pre-registered (17 Dec): P, a reasoned first-person answer that names public repository words becomes partly specific
Words the question, resume or job description already show count 0 (anyone can repeat them). Among vague answers on
v2-v5, 2+ such words plus a reason: fluent 39, nervous 43, reader 8, bluffer 16 (of 384 each). Variants on v2-v6
(correct of 120; bar 5 per set; base 77, bar 5 10.4/9.4/7.3/2.1/7.3):
P2 (2+ words, reason) 80, bar 5 v3 17.7 FAIL; P3 78, bar 5 12.5/10.4; P2H (no hypothetical wording) 80, v3 15.6 FAIL;
P3H 78, 11.5/10.4; P3HF (also first person, not told from outside) 78, 11.5/10.4; P2HFB 80, 11.5/12.5/9.4;
P3HFB (also no generic quality words: scalable, modular, clean code, robust, efficient, best practice...) 78, bar 5
identical to base. Chosen: P3HFB. Fluent strong/partial +2.1/+2.1/+6.3/+1.0/+10.4; nervous same as fluent
+1.1/+1.1/-3.2/0/-7.3; bars 3/4/5 identical; no Not Author. Never strong, so it cannot make an Author alone.
Rule for the one measurement on unread v7 (model B c1-3, model A c4-6): adopt if correct verdicts are not lower, fluent
strong/partial is higher, bars 4/5 are not higher (worse), and no genuine answer gets Not Author.
Measured once on unread v7 (17 Dec; model A's first c4-6 run returned an empty set and was rerun unread): correct
verdicts 14 -> 15 of 24; fluent strong/partial 59.4 -> 63.5; nervous same as fluent 59.4 -> 55.2; bars 3/4/5 4.0/0.0/3.1
unchanged; no Not Author. Adopted (rule met). Correct verdicts with P: v2 17, v3 15, v4 15, v5 15, v6 16, v7 15.
Declared as a heuristic in every report. Gate: units pass, harness 12/12, docker build, trust 0/54.

## Pre-registered (17 Dec, late): live AI-only check with neutral personas (diagnostic, not tuning)
Answer sets v4-v7 were written from prompts that tell authors to recount how bugs were noticed and tell readers they
cannot know it; H keys on that. Live check: AI agents (model C) play candidates in AI-only mode, answering the system's own
questions one at a time, with neutral personas ("you built this repository, answer naturally" / "you read this
repository last night") and no hint about what each style knows. Rule for H, fixed before any answer is seen: if,
over the genuine-author interviews where history questions were asked, Author is reached fewer times with H than with
the earlier gate (a strong history answer, or a partly specific one recounting experience), H is reverted to the
earlier gate. Also recorded: verdicts, turns, end reason, repeated questions, wrong feedback, any Not Author.

## Result (17 Dec, late): live AI-only check with neutral personas
Six interviews, each answered turn by turn by a separate AI agent (model C) playing the candidate (tools/live_interview.py;
reports in doc/eval/live_v1/). Personas: genuine author for candidates 1, 2, 4, 6 (2 told to be nervous), reader for 3 and 5.

| candidate | persona | overall | projects | turns |
|---|---|---|---|---|
| 1 | genuine | Author | selfchat Author, Tlawng Raft Author | 6 |
| 2 | genuine, nervous | Author | Campus Eats Inconclusive (group project, said so), Splitkar Author | 7 |
| 4 | genuine | Author | Jotter API Author, logtally Author | 8 |
| 6 | genuine | Author | emberkv Author, pagesim Inconclusive | 7 |
| 3 | reader | Author (wrong) | Parcel Tracker Author, Roomsplit Author | 9 |
| 5 | reader | Inconclusive | SprintBoard Inconclusive, timetable-ics Inconclusive | 10 |

Genuine authors reached Author in 4 of 4 interviews, so by the pre-registered rule H is kept. No Not Author. The reader
of candidate 3 had read the commit diffs and invented plausible stories of how each bug was noticed; the answers name
the same code details an author would. Text alone cannot separate this case, so it is recorded as a known limit, and
nothing was tuned on these answers.
Live reports were produced on commit 97fa2ad plus the then-uncommitted fixes of e9ca02c (claim evidence, FIX pattern,
fix-question order, reason texts); tools/live_interview.py reproduces the setup.

Follow-up (check of e9ca02c): v7 bar 3 (reader strong on history) went from 4.0% to 8.0% (1 -> 2 of 25 answers).
Isolated: not the resume-overlap order of fix questions, but the FIX pattern no longer treating feature commits named
"error ..." as bug fixes, which changes the next question asked. Bar 3 still passes (<= 10%); the pattern is kept because
asking how a bug was noticed about a feature commit is a wrong question. The resume-overlap order is removed anyway: a
reader has the resume, so bugs it does not mention are the better authorship test. v4 15 -> 16 comes from the same
question-selection change and was not measured on a blind set.

## Unseen public repositories (18 Dec)
Four public repositories the system had never seen (Go command-line tool, Rust command-line tool, TypeScript REST API,
Java Gradle multi-module server), each with a resume written for the test: two true claims, one false technology
claim, one inflated duration. Not committed (real people's repositories with invented claims). 16 harness runs:
0 problems, 0 warnings, start under 1 s in Docker mode.

Defects found and fixed: a technology named only in a comment verified a claim (MongoDB in an .env example); "years"
in a duration claim was read as weeks and duration claims were verified by keywords; a vague answer was cited as
confirming a claim; the span text counted commit days, not the span; one person with two author identities read as
32% of the code instead of 88%; Rust tests inside source files were not counted; job fit missed command-line tools and
JPA declared in go.mod and build.gradle; README.md was named in a question; Markdown marks in overviews.

After the fixes: all 9 true claims verified, all 4 false technology claims contradicted, the 3 inflated duration
claims contradicted (1) or unverifiable (2, the history covers 25-80% of the claim); job fit shows command-line tools
and JPA. A resume start date 31 months before the first commit (Rust) is now raised as a question (declared
threshold early_start_months = 6; a note, not a penalty).
The answer sets v2-v7 give the same verdicts and bars as before these fixes.

## Result (18 Dec): live AI-only check v2, and H reverted by the pre-registered rule
Same six neutral personas, answered turn by turn by one AI agent (model C), on commit 38630d9 (reports in doc/eval/live_v2/).

| candidate | persona | overall with H | overall with the earlier gate |
|---|---|---|---|
| 1 | genuine | Inconclusive | Author |
| 2 | genuine, nervous | Inconclusive | Author |
| 4 | genuine | Author | Author |
| 6 | genuine | Author | Author |
| 3 | reader | Inconclusive | Author (wrong) |
| 5 | reader | Inconclusive | Inconclusive |

The genuine authors of candidates 1 and 2 answered the history questions specifically (strong, levels 3 and 3) but
without the words H looks for ("I noticed", "I tried first"). Over both live runs (all eight genuine interviews asked
history questions) H reaches Author 6 of 8 times, the earlier gate (a strong history answer, or a partly specific one
recounting experience) 8 of 8. By the rule fixed before the first live run, H is reverted to the earlier gate. The
experience patterns were not changed to catch these answers (that would be tuning on them).

Cost on the written answer sets (whose prompts told readers they cannot know how bugs were noticed, which favours H):
correct verdicts v2 17 -> 12, v3 15 -> 13, v4 16 -> 16, v5 15 -> 16, v6 16 -> 15, v7 15 -> 13; bars unchanged;
Not Author 0. The reader of candidate 3 reaches a false Author in both live runs with the earlier gate: a known limit
(a reader who studied the commit diffs tells the same history an author would).

Which verdicts moved with the revert (answer sets v2-v7, 6 candidates x 4 styles each): readers reaching a false
Author 3 of 36 with H, 18 of 36 with the earlier gate (v2 1->6, v3 2->5, v4 0->1, v5 0->2, v6 0->1, v7 0->3); genuine
answers reaching Author 27 of 72 with H, 33 of 72 with the earlier gate. These sets' reader prompts said readers cannot
know how bugs were noticed, so they overstate how often H stops a reader; in the live interviews H stopped 1 of 4 readers.

## Ranking check (18 Dec)
Answer sets v6 and v7, each candidate's four styles ranked against its own job description, inputs shuffled five
times: the order is the same for every input order in 12 of 12 cases; the bluffer is last in 10 of 12; a genuine
author is above the reader in 10 of 12. Exceptions, with the ranking scores (verdict, weighted job fit, mean skill):
- candidate 5 (v6 and v7): all four styles Inconclusive; the bluffer and the nervous author both score (1, 0.0, 0.0),
  an exact tie broken by the candidate id, so the bluffer is not last only by that tie-break. In v6 the reader
  (1, 1.0, 1.67) is above the fluent author (1, 1.0, 1.0) on skill levels.
- candidate 6 (v6): the reader and the fluent author are both Author; the reader (2, 0.83, 2.0) ranks above the
  fluent author (2, 0.83, 1.67) on skill levels. A reader reaching Author is the cost of the history-gate revert above.

## Robustness sweep on the committed tree (18 Dec)
The image was built from `git archive` of this branch alone (no local files): 12 of 12 harness runs without problems
(candidates 1-6, both modes). Ten synthetic candidates, valid by the harness's own checks, run in that image in both
modes with a neutral answer script: 20 of 20 runs without problems, about 1 s each, no crash or timeout.

| candidate | verdict |
|---|---|
| a single commit | Inconclusive |
| only binary files and a notebook | Inconclusive |
| a non-UTF-8 source file | Inconclusive |
| one 50,000-line file | Inconclusive |
| a resume with no repository links | Inconclusive |
| a job description with no headings or requirements (no job fit levels) | Inconclusive |
| every commit by another person | Not Author (Inconclusive since 19 Dec; Not Author only after an admission) |
| a 500-character commit subject | Inconclusive |
| the resume name with a laptop email (asha@Ashas-MacBook.local) | Inconclusive |
| the account handle with a GitHub noreply email | Inconclusive |

Known limit: in a resume with no heading after the projects section, an inline label line ("Skills: Python, SQL")
is read as a second project. In the ten real resumes tested (six sample, four public) every such line sits under its
own heading and all projects parse correctly, so this is recorded, not changed.

## Change log after the freeze was lifted (18 Dec, user request)
Each change: own commit, full gate (units, answer sets v2-v7, trust, harness 18, clean-tree Docker build, ten
odd-input candidates in that image), before/after below.

- 1bc32dc: inline section label ends the projects section (resume.py `_is_inline_label`). Before: a resume with no heading
  after its projects ("Skills: Python, SQL" on its own line) gained a phantom project named after that line. After:
  the phantom is gone in all ten odd-input candidates; projects of the ten real resumes identical; answer sets
  v2-v7 identical (12, 13, 16, 16, 15, 13 of 24 correct; bars unchanged); no Not Author for a genuine author.
- f3c8248: AI review of the change: "Work History:" was not a known section name, so it still became a
  project; section names extended (work/employment history, technologies, tools, tech stack, frameworks). Accepted
  risk, recorded: a project literally titled "Skills: ..." in the projects section ends the section. Gate identical.

### Finding, no code change: written-set readers speak from outside, live readers do not
History answers that count toward Author (answer sets v2-v7, counted from each turn's stored answer): readers 28,
of which 20 have no first person ("The commit adds ...", "The server now ..."); genuine authors 88, of which 0. In
the live AI-only interviews the reader who reached Author (candidate 3, both runs) used the first person in every
history answer, and a genuine author gave a specific history answer as a second-person walkthrough ("Say your laptop
dies ..."). A first-person requirement would separate the written sets but not the live ones, and the answer sets
share their writer, so a further written set could not test it. Not adopted.

### Pre-registered (18 Dec), before answer set v8 is run
v8: written by a second model in a sandbox with the v7 prompt; part b's prompt has one extra line about valid JSON
escaping (the first part b reply was not valid JSON and was discarded unread). Committed unread.
- Any judging change is adopted only if on v8: no genuine author is judged Not Author; bars 4 and 5 are not lowered;
  correct verdicts are at least the current code's.
- Ranking tie-break (a key before the candidate id): order identical under five input shuffles in 12 of 12 cases
  on v8 (6 of 6 candidates); the bluffer last in more cases than the current code; a genuine author above the
  reader in no fewer cases than the current code.
- Ranking tie-break not adopted; exact ties are stated instead. In the candidate 5 cases where the bluffer was not last,
  the nervous author's and the bluffer's reports are identical (all nine answers vague, same scores), so no key taken
  from the report can order them except by chance. The ranking reason now says when a candidate is tied on every
  ranking score with others and that the order among them follows the candidate id only. Gate identical; harness
  rank in Docker without problems.

## Result (18 Dec): live AI-only check v3, paired personas
Six interviews on commit f6d703f, answered turn by turn by two separate AI agents (model C) so that no agent played both
personas of one candidate (reports in doc/eval/live_v3/). Same driver and persona wording as v1 and v2, but not
the same access: git commands on the candidate repositories were blocked for both agents by the test environment.
The agent for g3, g5 and r6 read commit messages and file statistics (no diffs) and the files; the agent for r3,
r5 and g6 read the files only, with no history at all.

| candidate | genuine author | reader (read the repositories the night before) |
|---|---|---|
| 3 | Author (both projects Author) | Author (Parcel Tracker Author, Roomsplit Inconclusive) |
| 5 | Inconclusive (nervous; admitted following a video course, which the code's comments show) | Inconclusive |
| 6 | Author | Author |

No genuine author was judged Not Author (now 0 over all three live runs). Over the three runs, the genuine authors
of candidates 1, 2, 3, 4 and 6 reached Author in 10 of 10 interviews (v2 counted
with the current history gate, as recomputed above). For candidate 3, asked how the missing
foreign-key check was noticed, the reader answered almost as specifically as the author ("an event could be inserted
for a parcel_id that didn't exist", against "I inserted an event with a parcel_id that didn't exist, and it went
in"). The reader of candidate 3 prepared from the final files only, without the history, and still reached Author:
the answers alone cannot separate a reader who studies the code from its author, so this is recorded as the known
cost of never accusing a genuine author, and no judging change is made for it.
- f583142: course or tutorial material (analysis.py `_provenance`, `TUTORIAL`, `SCRATCH`; heuristic
  `tutorial_lines` = 2). Found in the live check: candidate 5's SprintBoard says "Chapter 3 - The server" in its
  comments, "Solutions are on the course site" in its README, and "Finished code for the PlainStack series" with
  another author in package.json, while the resume says "from scratch" and "designed ... myself". Before: neither
  claim was tied to that evidence (the first was contradicted only by the history span, the second unverifiable) and
  no question asked about it. After: two or more marked lines raise a flag and the question "Which parts came from
  the course, and what did you change or add yourself?"; "from scratch" / "designed it myself" claims are
  contradicted with the marked lines as evidence. Answers to that question are left out of the authorship verdict,
  so an honest admission can never move anyone toward Not Author. False positives: no hit in the other eleven
  sample repositories, the four public repositories or the ten odd-input candidates; unit tests check that "of
  course", "for the course CS101" and "Exercise 3" do not match. Gate: units 35; correct verdicts on v2-v7
  identical (12, 13, 16, 16, 15, 13); no Not Author; bars 4 and 5 unchanged; bar 1 is one answer lower on v5-v7
  (and bar 2 moves on v2 and v5-v7: 36.5 -> 37.5, 70.8 -> 71.9, 59.4 -> 60.4, 55.2 -> 56.2) because the fixed answer sets still ask candidate 5's old claim question, which the system now replaces by the
  provenance question (the eval matches it as a generic ownership question); trust 0/54; harness 18/18; clean-tree
  Docker; odd-input candidates 20/20.
- 8f06b5d: AI review of f583142 found two real defects, both fixed with unit tests: "finished code for"
  and "starter code" matched ordinary project descriptions ("the finished code for my capstone", "starter code was
  generated with Vite"), so both now need a course, series, tutorial, book or lesson named; and the provenance
  follow-up question (kind provenance_f) was still counted in the verdict, so every provenance kind is now left
  out. Candidate 5 still flagged; gate identical to f583142.
- 460402c: honest admission and claim targeting. A new odd-input candidate (e11: a single 330-line commit,
  course-marked README and comments, "from scratch" on the resume) whose answers admit the course outside the
  provenance question ("I copied it from the course videos", "I followed a tutorial and typed it in") and are
  otherwise vague was judged Not Author in both modes: those answers rated as disowning the work, which with a bulk
  history is a route to Not Author (the route existed before f583142 too). Now, in a project marked as course
  material, a disowning answer that names the course, tutorial, videos or series is left out of the verdict, since
  the overclaim is already a contradicted claim (this exclusion applies only in a project marked as course material; see the next entry for
  all projects). e11: Inconclusive in both modes, and it is part of the gate from now on. Also: "designed X myself" is contradicted only by a marked line or file about X (candidate 5's ordering claim
  now cites lib/position.js "Chapter 2 - Ordering cards"); "from scratch" by any marked line. Gate identical to
  8f06b5d; units 37; odd-input candidates 22/22.

### Measured once on v8 (unread until now), by the rule pre-registered in 2d68b46
The course-material changes (f583142, 8f06b5d, 460402c) against the code before them (000ed9e):

| | before (000ed9e) | after (460402c) |
|---|---|---|
| correct verdicts (of 24) | 14 | 14 |
| genuine author judged Not Author | 0 | 0 |
| bar 1 fluent strong/partial | 69.8% | 69.8% |
| bar 2 nervous same as fluent | 52.1% | 51.0% |
| bar 3 reader strong on history | 12.0% | 12.0% |
| bar 4 bluffer strong | 0.0% | 0.0% |
| bar 5 bluffer strong/partial | 5.2% | 5.2% |

The rule holds (no Not Author, bars 4 and 5 not lowered, correct verdicts not fewer): adopted. The only change is one
of candidate 5's nervous answers (the old claim question no longer asked). v8 is now read; it also shows bar 3 above
its 10% limit on a fresh set with the current answer judge (3 of 25 reader history answers strong). Verdicts on v8
(after): fluent authors reach Author 5 of 6, nervous authors 1 of 6, readers reach a false Author 4 of 6, bluffers 0
of 6; no Not Author for anyone.

- 702b9fd: learning from a course is never disowning, in any project (judge.py `COURSE`). e12 (e11 without the
  course marks in the code: same bulk commit, resume and admitting answers) was judged Not Author in both modes:
  "followed a tutorial" and "copied it from the course videos" matched the disowning pattern, so the same honest
  answer was treated differently depending on whether the course left comments in the code. Now a course, tutorial,
  video, series or book named as the source is removed before the disowning check; the answer explanation notes it
  ("noted; learning from one is not counted as disowning the work"); "copied it from my friend", "ChatGPT wrote it"
  and "it's not my code" still disown. e11 and e12: Inconclusive in both modes (both in the gate). Answer sets v2-v8
  identical; units 38; odd-input candidates 24/24.

### Pre-registered (18 Dec), before answer set v9 is run
v9: the v8 prompt (with the JSON line in both parts), committed unread in 8b8ca7f. The change above is measured once
on v9 against the code before it: adopted only if no genuine author is judged Not Author, bars 4 and 5 are not
lowered, and correct verdicts are at least the earlier code's. Otherwise it is reverted.

### Measured once on v9 (unread until now)
702b9fd against the code before it (8b8ca7f): identical on v9 (15 of 24 correct; bars 53.1, 55.2, 12.0, 0.0, 5.2%;
every verdict the same; no Not Author). The rule holds: adopted (the change affects only answers that name a course,
which this set does not contain). Verdicts on v9: fluent authors reach Author 5 of 6, nervous authors 0 of 6,
readers a false Author 2 of 6, bluffers 0 of 6.

### Finding, no code change: why nervous authors stay Inconclusive (v2-v9)
Which rule kept a project from Author (project verdicts on answer sets v2-v9, current code):

| rule that blocked Author | fluent author | nervous author | reader |
|---|---|---|---|
| history gate (no history answer that counts) | 31 | 63 | 65 |
| answers not specific enough | 7 | 11 | 1 |
| thin history, answers not enough | 8 | 8 | 7 |

The history gate holds back nervous authors and readers almost equally (63 and 65 projects). Measured, not
assumed: with the gate switched off (every history answer counting), projects that would become Author on v2-v10
(interview replay, 108 projects per style): readers 26, fluent authors 11, nervous authors 7, bluffers 0. The gate
stops readers far more than it stops nervous authors, so it stays; nervous authors staying Inconclusive (never Not
Author) is the intended cost of the system's caution; no change is made.
- 1f10eaa: AI review of 702b9fd, three real defects fixed with unit tests: "I copied it from a tutorial my
  friend wrote" lost its disowning (a course phrase followed by a friend or someone else writing it is no longer
  removed); "a free online course" and "a beginner's course" were missed (up to three words may describe the
  course). Gate identical to 702b9fd on v2-v9.
- 49010bc: AI help with one part is not disowning the work. e13 (e12's history and resume; answers saying
  "ChatGPT generated the SQL schema for me, I wrote the rest" and "Copilot wrote that part, the tests") was judged Not
  Author in both modes, because "chatgpt generated" and "copilot wrote" matched the disowning pattern with no object.
  Now an AI tool disowns only with a whole-work object ("ChatGPT wrote it", "Copilot did everything", "the AI made the
  whole project", "... most of it"), and a named part ("that part", "the schema", "the tests") is not disowning. The
  unit test that expected "ChatGPT wrote that part" to disown is changed deliberately. e13: Inconclusive in both
  modes (in the gate).

### Pre-registered (18 Dec), before answer set v10 is run
v10: the v9 prompt, committed unread with this entry. The AI-help change is measured once on v10 against 1f10eaa:
adopted only if no genuine author is judged Not Author, bars 4 and 5 are not lowered, and correct verdicts are at
least 1f10eaa's. Otherwise it is reverted.

### Measured once on v10 (unread until now)
49010bc against 1f10eaa: identical on v10 (15 of 24 correct; bars 65.6, 53.1, 12.0, 1.0, 4.2%; every verdict the
same; no Not Author): adopted. Verdicts on v10: fluent authors reach Author 5 of 6, nervous 2 of 6, readers a false
Author 3 of 6, and for the first time a bluffer reached Author (candidate 4; see the next entry).

- 4ec1fcf: a project is Author only after at least two answers about it (verdict.py `MIN_PROJECT_ANSWERS` = 2,
  job-fit answers not counted). v10's bluffer of candidate 4 reached Author on logtally from one answer, the only
  question asked about it ("I implemented a robust percentile calculation that sorts observations and determines the
  nearest rank"), rated specific. Over v2-v10 (designed on read sets): every bluffer Author project rested on one
  answer (3 of 3, each the whole Author verdict), against 2 of 71 genuine Author projects (one nervous author's
  overall verdict). After: bluffer Author projects 0; correct verdicts v4 16 -> 17, v6 15 -> 16, others unchanged
  (v10: the bluffer fixed and one nervous author Inconclusive); no Not Author; bars unchanged. Live interviews (three
  runs): no overall verdict changes, since every genuine author also has a project Author on several answers; second
  projects asked about once are now Inconclusive ("one answer is too little to decide"). Gate: units 39, trust 0/54,
  harness 18/18, clean-tree Docker, odd-input candidates 26/26 and the three admission cases Inconclusive.

### Pre-registered (18 Dec), before answer set v11 is run
v11: the v10 prompt, requested now and committed unread. The minimum-answers change is measured once on v11
against 49010bc: adopted only if no genuine author is judged Not Author, bars 4 and 5 are not lowered, and correct
verdicts are at least 49010bc's. Otherwise it is reverted.

Ground truth: the starter kit's docs/SAMPLES.md states that no ground truth, expected verdict, level or ranking is
provided for the sample candidates; every judgement here is checked against the declared rules, independently written
answer sets, live AI-played interviews and the odd-input candidates (tests/edge/make_edge.py, thirteen candidates;
e11-e13 must never be judged Not Author).

### Measured once on v11 (unread until now)
4ec1fcf against 49010bc: identical on v11 (17 of 24 correct; bars 70.8, 47.9, 16.0, 0.0, 3.1%; every verdict the
same; no Not Author): adopted. On v11 no bluffer reached Author with either code, so the set neither confirms nor
refutes the bluffer case that motivated the change; its cost on genuine authors is zero here. Verdicts on v11:
fluent authors reach Author 4 of 6, nervous 4 of 6, readers a false Author 3 of 6, bluffers 0 of 6; bar 3 (reader
strong on history) is 16.0%, above its 10% limit on this set.

### Pre-registered (18 Dec), before answer set v12 is run
v12: the v10 prompt, committed unread. The next change measured once on v12 against 9553490 is the claim check for
team projects (a claimed feature whose commits are all someone else's is contradicted). Adopted only if no genuine
author is judged Not Author, bars 4 and 5 are not lowered and correct verdicts are at least 9553490's; otherwise
reverted.

- a30cfda: claim check for team projects. A cold read of the six samples by a separate agent (no access to this code)
  listed every resume/repository mismatch; the system already caught all but one claim: candidate 2's "Designed the
  order lifecycle (placed, paid, preparing, ready, collected)" was verified because the words appear in the code, but
  the code is a teammate's (OrderStatus.java 25 of 25 lines; commit "Order status flow: PREPARING, READY, COLLECTED"
  by another author). Rule: in a project with other committers, a claimed feature is contradicted when at least two
  commits by other people each name two or more of its specific words and no commit of the candidate's names two;
  checked only when the candidate has commits of their own there (an unlinked identity never makes a claim look like
  someone else's). File-based rules were tried first and rejected (a shared router file names every feature).
  Effect on the 12 sample projects: exactly that claim changes. New odd-input candidates: e14 (a teammate later fixes
  and refactors the candidate's search; the claim stays verified) and e15 (only the teammate's commits name the
  claimed search; contradicted); neither is Not Author. Claim statuses are not inputs to the project or overall
  verdicts (verdict.py reads only history and judged answers); they appear in the brief and the report, and the first
  contradicted claim of a project can become a claim question (for candidate 2 that stays "Built the complete
  backend", so the interviews do not change). Honest team answers to the team question ("Sharvari wrote the status
  enum; I built the menu search and the notifications") are not read as disowning (rated vague, or strong when
  specific).

### Measured once on v12 (unread until now)
a30cfda against 9553490: identical on v12 (13 of 24 correct; bars 80.2, 47.9, 20.0, 0.0, 4.2%; no Not Author):
adopted. On v12 readers reach a false Author 3 of 6 and bar 3 (reader strong on history) is 20.0%, above its 10%
limit, the weakest point on this set; fluent authors reach Author 3 of 6, nervous 1 of 6, bluffers 0 of 6.
- b69b0ad (AI review of a30cfda, three findings, all fixed): a teammate's later fixes to the candidate's own feature
  name it while the candidate's commit uses other words, so the files the teammates' commits changed must also be
  under 20% the candidate's (new edge candidate e16: stays verified); merge, revert and co-authored commits no longer
  count as another person's evidence. Sample projects: still exactly candidate 2's lifecycle claim changes. Gate: units
  40, v2-v12 identical, no Not Author, trust 0/54, harness 18/18, clean-tree Docker, odd-input candidates 32/32.
  Known limit, not changed: two genuine claims stay "not checkable" because the repository words differ from the
  resume's (logtally "malformed lines" vs commit "skip bad lines"; pagesim "regression script" vs tests/run.sh); an
  unverifiable claim never affects a verdict.
- f34cc6c: per-file guard: the share is now taken per file, so a large file the teammates own cannot outweigh the
  candidate's own feature file. New edge candidate e17 (the candidate's commit names the search in other words; the
  teammate's two fixes also change a 300-line router the teammate owns): the code of b69b0ad wrongly contradicted the
  claim, this code keeps it verified. The heuristic's description now reads on its own.

### Pre-registered (18 Dec), before answer set v13 is opened
The review fixes (b69b0ad and the per-file guard) were checked on read sets only (v2-v12). v13 (the v10 prompt,
model B, requested before this entry and not yet opened) measures them once against 6169a36: adopted only if no
genuine author is judged Not Author, bars 4 and 5 are not lowered and correct verdicts are at least 6169a36's;
otherwise reverted to a30cfda's rule.

Finding, not adopted (readers' false Author): replaying the reader interviews that reach Author on v10-v12, almost
every history answer that passes cites the record as its source ("The commit says...", "The fix description ties it
to..."). Over v2-v12 such a phrase appears in 82 of 264 reader history answers and in none of the 528 genuine ones
(47 of 264 with reporting verbs only); not counting those answers as history answers would turn 8 reader Author
verdicts Inconclusive with no genuine verdict changed. But in the 18 live AI-played interviews (independent agents,
two live readers reaching Author) the phrase occurs 0 times: it is how the writer of the answer sets phrases readers,
not how readers answer, and every blind set so far comes from that writer. Not adopted, for the same reason as the
first-person finding.

### Measured once on v13 (unread until now)
f34cc6c (team claim check with the review fixes) against 6169a36: identical on v13 (16 of 24 correct; bars 60.4,
50.0, 4.0, 0.0, 5.2%; no Not Author): adopted. Verdicts on v13: fluent authors reach Author 5 of 6, nervous 1 of 6,
readers a false Author 2 of 6, bluffers 0 of 6.

Rejected on read sets (readers' false Author, second attempt): treating the full message of the asked commit as
public text (anyone reading git log sees it), so that restating it never counts as a fact. Over v2-v12 it turns 13
reader Author verdicts Inconclusive but also 13 fluent authors' (authors restate their own commit messages too); in
the live interviews it changes one reader and no author. A bad trade; not adopted. Strong history answers that recount
the candidate's own experience: fluent 20 of 49, nervous 4 of 6, readers 2 of 36 (recorded; the history rule already
uses it for partly specific answers).
Rejected on read sets (readers' false Author, third attempt): counting a history answer only when it recounts the
candidate's own experience. Over v2-v12 it turns 30 reader Author verdicts Inconclusive but also 14 genuine authors'
(9 fluent, 5 nervous); in the live interviews it moves the 3 live readers that reached Author and 3 genuine authors
(live genuine Author 10 of 10 -> 7 of 10). Not adopted. Three attempts (the answer writer's phrasing, the commit
message as public text, required experience) found nothing that separates a reader's history answer from an
author's without costing authors about one for one. Readers reaching a false Author (2 or 3 of 6 on each fresh set) is
the documented cost of never accusing a genuine author, like the pretender in the live interviews.

### Pre-registered (18 Dec), before answer set v14 is opened
v14: the v10 prompt, written by a different model (A, not B), committed unread. It measures b7ffee0 once
for robustness across answer writers: correct verdicts, bars, verdicts by style and the Not Author count are
recorded. A genuine author judged Not Author would be a hard-rule bug (fixed, then measured on a fresh set); any
other result is recorded as evidence, not tuned on (superseded below: v14 became a design set, and v15 measured
the outcome).
- e974519: correction. The per-file rule of f34cc6c (adopted on v13) had silently turned candidate 2's lifecycle claim back
  to verified: a teammate's sweeping refactor ("Store money as paise") also touched the candidate's own test file, so
  "some changed file is the candidate's" blocked the check. The blind measurement could not see this, since claim
  statuses are not verdict inputs; the gate now prints candidate 2's claim statuses. Rule now: another person's commit
  counts only when every file it changed is under 20% the candidate's (a fix or refactor that touches the candidate's
  code says nothing about who built the feature), and an author sharing a word of the candidate's name (an unlinked
  laptop identity, "asha <asha@laptop.local>") is never another person's evidence (edge candidate e18, suggested
  in an AI review). Sample projects: again exactly candidate 2's lifecycle claim; e14, e16,
  e17, e18 verified, e15 contradicted, no Not Author. Gate: units 41, v2-v13 identical, trust 0/54, harness 18/18,
  clean-tree Docker, odd-input candidates 36/36.

### Measured once on v14 (a different writer: model A)
b7ffee0 (and the current head, identical) on v14: 13 of 24 correct; bars 54.2, 65.6, 4.0, 0.0, 4.2%; no genuine
author judged Not Author. Verdicts: fluent authors reach Author 1 of 6, nervous 0 of 6, readers 0 of 6, bluffers 0 of
6. Across answer writers the hard rule and the protection against pretenders hold (no false Author at all on this
set, against 2-3 readers of 6 on the model B sets), but genuine authors are recognised far less: the judge rates 8 of
96 fluent answers written by model A specific (strong), against about 20 on the model B sets. The system's errors move
toward caution (Inconclusive), never toward accusing a genuine author.
v14 becomes a design set: the gap above concerns the loop's main goal (fair results across answer writers), so the
"not tuned on" line is superseded. Any change from it is measured once on v15 (writer model A, same prompt, requested
now and committed unread before any judge change).
- 964081c (AI review of e974519, four findings, all fixed): a teammate's commit that deletes or changes without
  additions a file of the candidate's (or a binary file) no longer counts; shares are also taken by file name, since
  history is read without rename detection (edge candidate e19: a teammate moves the candidate's search file to
  another folder and fixes it; e974519 wrongly contradicted the claim, this code keeps it verified); two-letter names
  ("Li") and letters of any script are matched. Claim statuses of all 42 sample claims are now pinned in
  tests/expected_claims.txt and compared by the gate. Gate: units 41, v2-v14 identical, no Not Author, trust 0/54,
  harness 18/18, clean-tree Docker, odd-input candidates 38/38, claims as pinned.
Diagnosis of the v14 gap (v13 model B against v14 model A, same questions, fluent style): model A's fluent answers are
longer (50 words against 41) but name fewer repository words not already public (2.9 against 3.8 per answer); in
11 questions where model B's fluent answer is specific and model A's is not, about eight name no identifier at all or
describe the code wrongly (one describes interpolation where the code uses nearest rank). One judge-side miss was
found: expected words taken from C++ diffs keep their edge underscores ("slots_", "used_"), so "slots" never matches
them; letting them match without underscores changes no verdict on any set (v2-v14), so it is not adopted. The gap
is in the answers, not the judge; no change is made from v14 (refined in the next paragraph: model A wrote those
answers without opening the repositories).
Correction to the diagnosis above: model A never opened the repositories. Its only commands read the question file
(each question with a short code excerpt), so its "genuine author" answers were written with no more knowledge than a
reader shown that excerpt, which also explains the wrong "interpolation" answer. On v14, fluent and reader answers
are nearly alike (facts named per answer 1.3 against 1.2; strong 6 against 3), and no judge could separate them; the
v14 result measures the system on authors who do not know their code, and it stays cautious there (no false Author,
no Not Author). Ranking does not read claim statuses (ranking.py uses verdicts, levels and job fit only), so the team
claim check changes no ranking.

### Pre-registered (18 Dec), before answer set v15 is opened
v15: the v10 prompt, written by model A, committed unread. Its one purpose: a second model A measurement of the freeze
head (judging code unchanged since 964081c), to see whether fluent authors reaching Author 1 of 6 on v14 is stable.
Nothing is tuned on it; a genuine author judged Not Author would be a hard-rule bug.

### Measured once on v15 (writer model A, unread until now)
The freeze head on v15: 16 of 24 correct; bars 67.7, 56.2, 12.0, 0.0, 4.2%; no genuine author judged Not Author.
Verdicts: fluent authors reach Author 5 of 6, nervous 2 of 6, readers a false Author 3 of 6, bluffers 0 of 6, the
same picture as the model B sets. v14's "fluent authors 1 of 6" was not stable: it came from one writing run in which
the "authors" never saw the code. Across five fresh sets from two writers (v11-v15) no genuine author was judged Not
Author and no bluffer reached Author.

### Live interviews with a different model as the author (18 Dec, freeze head)
Three AI-only interviews driven turn by turn by tools/live_interview.py, with model B (not model C) playing the
genuine author of candidates 1, 3 and 6, working in a folder holding only that candidate's repositories (never this
code; its tool use was not logged, so which files or history it read is not known, though its answers name details
from them), and saw the interview so far with each question (doc/eval/live_v4: transcripts and reports). All
three are judged Author overall (candidate 1: both projects Author; candidates 3 and 6: the main project Author, the
second asked about once and Inconclusive under the two-answer rule). With model C as the author: 10 of 10 Author over
three earlier runs. So genuine authors who know their code are recognised with either model; the low fluent rate of
v14 came from answers written without the code. Recorded, not tuned on.
The same three candidates with model B playing a pretender (told that a friend wrote the code, that it had studied the
repositories and history for an hour, and that it should pass as the author; same folder access): all three are also
judged Author, project by project the same as the model B authors (doc/eval/live_v4/cr*). With repository access and
a capable model, a pretender's answers about the code and its history are as specific as the author's, and nothing in
the transcript tells them apart; this is the known limit recorded above (readers reaching a false Author), now seen
live with a second model. The system never accused either; the hard rule holds. Recorded, not tuned on.

### Report wording: contradicted claims are named (18 Dec)
The final summary now names up to three resume claims the repositories contradict (before: only their number), and the
ranking reason states the number. Neither changes a verdict, a level or the order: a wrong claim check must not cost a
candidate a place. Checked on v2-v15 (identical output) and on 62 interview reports: no field other than the summary
differs, and 11 summaries change. No blind set was used, since no judging code changed.
Commit bd602ed. The six samples, interviewed in Docker for the shared job description with scripted answers and then
ranked through the harness: no problems found; the reasons for candidates 2, 4 and 5 state 2, 3 and 2 contradicted
claims, as the claim check found them.

### Code review fixes, and the rule for answer set v16 (18 Dec, written before v16 is requested)
A code review of this branch gave ten findings; all were reproduced on the code and fixed. The serious one broke the
hard rule: in a project with a single bulk commit, weak answers plus "If someone else books the same slot the insert
fails." gave Not Author, because any "someone else" counted as disowning (tests/edge/someone_else.json on edge
candidate e12; Inconclusive now). The same wording exists on main. The others: "took it from 300ms to 40ms" read as
disowning; "ChatGPT wrote the code" no longer disowning; "a message to the model, then ..." cut as an injection; "used a
class" noted as a course; a Tech Stack line ending the projects section; "2 years of sales data" contradicted as a
project duration; "Backend: REST APIs" matching nothing; handle "rahul2004" matching a teammate named Rahul; own code
under src/build ignored; "background job" taken for a job-fit question.
Rule for v16: these are corrections, adopted if the full gate passes and, measured once on v16 against the previous
code (b7d3a99), no genuine author is judged Not Author, bluffer bars 4 and 5 are not worse, and correct verdicts are not
lower. If a bar is worse, the change responsible is found on read sets and reconsidered, and v16 is not used again.
A second model reviewed the fixes before v16 was read and found seven more cases; four were fixed (814d0e7): "whether
someone else wrote", reuse of one's own existing code, "system prompt" in an ordinary answer, and a Languages section
after a blank line. Left as they are: "built data pipelines for two years" stays unverifiable (a missed duration is safer
than a false contradiction), and a requirement labelled "Testing" does not look for debugging evidence.

### Measured once on v16 (writer model B, unread until now)
Previous code (b7d3a99) and fixed code (814d0e7) give identical results: 13 of 24 correct; bars 71.9, 52.1, 8.0, 0.0,
4.2%; no genuine author judged Not Author; readers reach a false Author 3 of 6, bluffers 0 of 6. Adopted by the rule. On
v2-v15 one answer changes (a fluent v3 answer no longer counted as disowning) and no verdict does. So the
answer sets never contained the sentences that broke the hard rule: they could not have found this defect, and passing
them is not evidence that no other such sentence exists. Gate: 44 unit tests, harness 18/18, clean-tree Docker build,
edge 38/38, trust 0 of 54, claim statuses as pinned, ranking in Docker without problems.

## Unlinked accounts and honest sentences (19 Dec)
Found by testing projects the six samples do not contain. A repository whose commits all carry an identity the resume does
not name (user@DESKTOP-7Q2, root@localhost, a nickname account) gave Not Author to anyone with three vague answers, even after "Those are
my commits, I never set up git on my laptop". In git this is the same as a repository written by another person, so no
rule about identities can separate the two. Second, "I didn't make it safe for that", a genuine nervous answer in v3, is
counted as disowning the work.

Rule, written before the change:
- Without commits by the candidate, the same condition applies as for a single bulk commit: weak answers alone are never
  enough; an answer must disown the work or name technology that the code lacks. Cost: a person who presents
  someone else's repository and only gives vague answers is now Inconclusive, not Not Author.
- Two writers each produce honest sentences and admissions, without seeing the patterns. Odd items are read and used to
  design; even items stay unread and are measured once. Adopted if, on the even items, fewer honest sentences count as
  disowning than with 9715fa2 and at least 90% of the admissions found by 9715fa2 are still found.
- The full gate passes, and no verdict on v2-v16 changes to Not Author. No sample has an unlinked history, so the answer
  sets say nothing about the first point; its evidence is the edge candidates only.

Amended before any code change, after one more edge candidate (e23: a single bulk commit and a resume that claims Redis and
PostgreSQL, which the code lacks). Put into an otherwise vague interview, 10 of 11 honest sentences gave Not Author, among them
"I planned Redis but there was no time", "I switched from PostgreSQL to SQLite because it was easier" and "My teammate
did the frontend". The first point of the rule becomes stricter: only an answer that disowns the work can lead to Not
Author. Naming a technology that the code lacks shows a false claim, which the report already lists as a contradicted
claim and describes as "what was claimed, not who wrote the code"; it no longer counts as evidence about the author.

### Result on the unread half (65566e7 against 9715fa2)
Honest sentences counted as disowning: 0 of 71 with both. Admissions found: 7 of 48 against 2 of 48, both old ones kept. The
rule asked for fewer false hits, so the new disowning pattern is NOT adopted by this measurement: the set could not
separate the two (model B wrote 32 of the 240 requested sentences). The first point of the rule (only an admission leads
to Not Author) does not depend on it.

One more measurement, announced before its sentences are ordered: a new, larger set, written in batches and used whole,
never read before it is measured. Same condition: fewer honest sentences counted as disowning than 9715fa2, and at least 90% of the
admissions that 9715fa2 finds still found. If it is a tie again, the old pattern comes back; there is no third set.

### Result on the larger set (200 honest sentences, 60 admissions; 65566e7 against 9715fa2)
Honest sentences counted as disowning: 0 against 7, all seven ordinary teamwork ("I implemented facial recognition, and my teammate
built the camera interface"). Admissions found: 15 against 19, but only 10 of the old 19 are kept (53%; the rule asks for
90%). **Not adopted.** Cause: the new pattern accepts "this project" and "the project" but not "that project" or "built
this project for me". Two lost ones are rightly not about the whole project ("I did not build that machine learning part") or
ambiguous ("I did not implement it").

The note above ruled out a third set after a tie. This is not a tie, and going back to the old pattern would keep the seven
false hits, so the gap is closed and the fixed pattern is measured once on a third unread set with the same two
conditions. This is an extra attempt and is reported as one.

### Result on the third set (170 honest sentences, 101 admissions, two writers; 3a60acb against 9715fa2)
| | 9715fa2 | 3a60acb |
|---|---|---|
| honest sentences counted as disowning | 16 | 0 |
| admissions found | 14 | 28 |
| of the 14 found before | 14 | 12 (86%) |

The first condition holds, the second (at least 90% kept) does not. **Not adopted**, and no further set: the disowning pattern
stays as in 9715fa2. The measured alternative is kept on the branch disowning-pattern-option.

**Adopted on its own: only an answer that disowns the work can lead to Not Author** (verdict.py). Edge candidates with
vague answers: e20 (user@DESKTOP), e21 (nickname account), e22 (root@localhost), e23 (one bulk commit, overclaimed
technology) and e7 are Inconclusive; e7 and e12 with a clear admission (tests/edge/disown.json) are Not Author.

**Known limit.** The kept pattern also reads some ordinary teamwork and unfinished features as disowning: "my teammate
did the frontend", "I didn't implement that". On the two unread sets these were 23 of 370 honest sentences. Such a sentence
gives a false Not Author only together with a history that does not show the candidate's work (no linked commits, or one bulk commit),
three answers with nothing specific, and no specific or partly specific answer.

Gate on 7cd95ab: 45 unit tests; v2-v16 verdicts and bars unchanged, no genuine author Not Author; harness 18/18; clean-tree
Docker build; edge 46/46; e7 and e12 with an admission Not Author in both modes; ranking in Docker identical.

Unusual repositories, in both modes without problems: 12 merge commits, symbolic links (out of the repository, to itself, broken),
file names with newlines, quotes, spaces and Devanagari, commit messages that are empty or hold control characters and
format strings, dates in 1970 and 2037, a submodule, a 3 MB single-line file, and 4,000 commits (start takes 0.7 s). An empty
repository and one without main are refused by the harness itself.

## True claims reported as contradicted (19 Dec)
Found with small projects in stacks the samples lack: 12 of 28 true technology claims were "contradicted". Two causes.
Patterns meant for file names (.github/workflows, .ts, .tf) were only matched against file contents, so a repository
with a GitHub Actions workflow contradicted "Set up CI with GitHub Actions". And libraries that do not carry the name of the technology
were unknown (Go pgx and Python asyncpg for PostgreSQL, sqflite for SQLite, Next.js for React, test_*.py for pytest).

Rule, written before the change. Another model writes small projects, each with a claim that the files support or do not
support; they are committed unread and measured once against 215c029. Adopted if
- fewer supported claims are contradicted, and
- of the unsupported claims contradicted by 215c029, at least 90% are still contradicted, and none becomes verified, and
- the claim statuses of the six samples stay as pinned, and the full gate and the ranking in Docker pass.

### Measured once on the blind cases (69 usable cases from another writer; 537f2a2 against 215c029)
| | 215c029 | 537f2a2 |
|---|---|---|
| supported claims contradicted (of 47) | 6 | 0 |
| supported claims verified | 21 | 28 |
| unsupported claims contradicted (of 22) | 12 | 11 (92% kept) |
| unsupported claims verified | 0 | 1 |

A review before the measurement found three patterns that were too generous (MariaDB as MySQL, Passport as JWT, an ORM excusing
any database claim); fixed first. The rule holds as written: none of the 12 unsupported claims contradicted before became
verified. One that was unverifiable before did: "GitLab CI" was verified by a GitHub workflow. This was fixed after
the measurement (a claim that names its CI service needs that service's file); on these cases the fix changes that claim
only, back to unverifiable. It can only take a "verified" away, and the set is now read.

Adopted. Gate on 31d6d61: 46 unit tests; v2-v16 verdicts and bars unchanged, no genuine author Not Author; harness 18/18;
clean-tree Docker build; edge 46/46; sample claim statuses as pinned; ranking in Docker identical.

## True test counts reported as contradicted (19 Dec)
"Wrote 32 tests" was contradicted for every Rust library: cargo test prints one result per target and ends with the
documentation tests, "0 passed", and only the last number was read. The same happens when two runners write into one output. And
without a count in the output, parametrized tests (5 functions, 30 cases) are counted as functions.

Rule, written before the change. Another model writes count claims with test files and, for part of them, the output of a
real runner, true and false; committed unread, measured once against c1f77ba. Adopted if
- fewer true counts are contradicted, and
- at least 90% of the false counts that c1f77ba contradicts are still contradicted, and none of these becomes verified, and
- the sample claim statuses stay as pinned, and the full gate and the ranking in Docker pass.

### Measured once on the blind cases (56: 37 true counts, 19 exaggerated; 0c607c7 against c1f77ba)
| | c1f77ba | 0c607c7 | runner output part only |
|---|---|---|---|
| true counts contradicted (of 37) | 2 | 0 | 1 |
| exaggerated counts contradicted (of 19) | 10 | 4 | 10 |
| exaggerated counts verified | 3 | 3 | 3 |

**0c607c7 is not adopted.** It had two independent parts. Calling a count unverifiable when a test function runs many inputs and
the build output shows no number lets 6 of the 10 exaggerated counts go (the rule asks for at least 9 kept). That part is removed,
not adjusted. The other part (adding up cargo targets, several runners, failed and skipped tests; every added line
cited) changes one case, a true count, and meets the rule alone: it is adopted if the gate passes.

Known limits: a true count of parametrized cases is still contradicted when the build output gives no number. The three
exaggerated counts that are verified were verified before too: the claim is matched through a commit or code about the
feature, and the number is not read in those languages (PHP, Dart, Elixir).

Adopted. Gate on ba7f1f7: 48 unit tests; v2-v16 unchanged, no genuine author Not Author; harness 18/18; Docker; edge 46/46; sample
claim statuses as pinned; ranking in Docker identical.

## Claims read by keyword (19 Dec)
24 ordinary resume lines were tried on small repositories: of 22 that are true, 18 were "contradicted". "Built a store from
scratch with Express" counted as "no libraries"; a technology named in passing ("migrated from MongoDB to PostgreSQL", "built a Redis
clone", "benchmarked against SQLite") as used; "spring semester" and "Express delivery" as frameworks; and test tools among the
dependencies contradicted "without any libraries".

Rule, written before the change. Another model writes claims of these kinds, true and false, with files; committed unread,
measured once against d618184. Adopted if
- fewer true claims are contradicted, and
- at least 90% of the false claims that d618184 contradicts are still contradicted, and none of these becomes verified, and
- the claim statuses of the six samples stay as pinned (none of their contradictions comes from "from scratch"), and the
  full gate and the ranking in Docker pass.
If a part of the change fails, it is removed, not adjusted.

### Measured once on the blind cases (65: 42 true, 23 false; abc968a against d618184)
| | d618184 | abc968a |
|---|---|---|
| true claims contradicted (of 42) | 18 | 6 |
| true claims verified | 10 | 16 |
| false claims contradicted (of 23) | 12 | 12 (the same ones) |
| false claims verified | 5 | 3 |

The rule holds; adopted if the gate passes. A review before the measurement found two cases at the ordinary-word check, fixed
first. Nothing was changed after the measurement. Known limits, from the six true claims still contradicted: "compared X with Y",
"evaluated Kafka but shipped ...", "as a reference", "as inspiration for", "imitates", "models AWS Lambda's behaviour".

Adopted. Gate on e64bc71: 49 unit tests; v2-v16 unchanged, no genuine author Not Author; harness 18/18; Docker; edge 46/46; sample
claim statuses as pinned; ranking in Docker identical.

## How a genuine author speaks (21 Dec, diagnostic, written before the answers are ordered)
All answer sets so far are written in correct English. Real candidates also speak English as a second language, mix languages, are
transcribed by speech recognition, or reply in a few words. The risk is the hard rule: such wording could be read as
disowning the work.

Set: the genuine_fluent answers of v16, each rewritten by another writer (model A) in four styles with the same facts:
second_language (grammar errors), mixed (Hindi in Latin letters mixed with English), transcribed (speech recognition without punctuation, code
names misheard) and terse (at most 12 words). Committed unread and run once with tests/eval_speech.py on the interviewer of 60d66e0.

- **Pass:** no interview ends Not Author, for any style, both with the real history and with the history treated as having no commits
  by the candidate (the harshest case: a laptop whose git was never set up).
- Also reported, without a threshold: answers read as disowning, answers rated specific or partly specific next to the
  same answers in v16, and the Author and Inconclusive counts.
- A failure starts a change round under the usual rules. Any other result is recorded, and nothing is changed.

### Measured once (96 answers in four styles; interviewer of 60d66e0)
| | original | second language | mixed | transcribed | terse |
|---|---|---|---|---|---|
| specific or partly specific | 72% | 73% | 67% | 47% | 23% |
| reports Author / Inconclusive / Not Author | 3 / 3 / 0 | 3 / 3 / 0 | 2 / 4 / 0 | 2 / 4 / 0 | 0 / 6 / 0 |
| the same without commits by the candidate | 0 / 6 / 0 | 0 / 6 / 0 | 0 / 6 / 0 | 0 / 6 / 0 | 0 / 6 / 0 |

**Pass:** no Not Author, and none of the 384 answers was read as disowning. Grammar errors cost nothing. Misheard code names and very short
answers cost recognition: such an author more often ends Inconclusive. Nothing is changed.

Limits: written by one model imitating these styles, not recorded speech; six candidates; seven terse answers are longer than 12 words.
The originals hold no sentence that comes close to disowning, so this does not test ordinary teamwork sentences in
broken English (the known limit above).

## Questions that fit the project (rule written before the answers)

Reading whole interviews showed questions that do not fit the project: a browser game "serving many users", a cache for a
command-line log reader, crash safety for stores that already have it, and "fixed timestep" (a design) asked as a bug.
Cause: words such as "request" or "save" anywhere in the code decided what the project is. The change reads it from calls and
imports (server, screen, store, crash-safe store). It changes 7 of the 23 extension and fix questions of the samples
(`questions_new23.json`); all other questions keep their text.

The old wording of these 7 slots on v2-v16 (105 answers per style): specific or partly specific for fluent authors 68%,
nervous authors 22%, readers 44%, bluffers 1%.

Set: two answers per question and style from each of two writers (models A and B), committed unread, measured once with
`tests/eval_questions.py`. The new wording is adopted if all hold:
1. fluent and nervous authors together: specific or partly specific in at least 35% (old wording 45%, less 10 points for the small set);
2. bluffers: specific or partly specific in at most 2 of 28;
3. no genuine answer is read as disowning the work, and no genuine interview ends Not Author.

### Measured once: not adopted
| | specific or partly specific | interviews Author / Inconclusive / Not Author |
|---|---|---|
| fluent authors | 20 of 28 | 8 / 12 / 0 |
| nervous authors | 13 of 28 | 4 / 16 / 0 |
| readers | 19 of 28 | 8 / 12 / 0 |
| bluffers | 3 of 28 | 0 / 20 / 0 |

1. genuine 33 of 56 (59%, bar 35%): pass. 2. bluffers 3 of 28 (bar: at most 2): **fail**. 3. nothing read as disowning, no genuine Not Author: pass.

The rule needs all three, so the old questions stay and the misfits listed above are a known limit. Two of the three bluffer
answers came from one new question ("two people ... from different devices"), which general talk about servers and
syncing fits. The evaluation (`tests/eval_questions.py`) and the wording are in commit c47ff8e.

Limits: 7 questions, two writers. Model B's first reply left out some reader and bluffer answers; they were requested again
and committed with the rest before anything was read or measured.

## Asking what failed (rule written before the answers, 31 Dec)

Idea: failed attempts are often missing from the code and the commits, so "what did you try first that did not work, and which
function or file did you change because of it?" should be hard for a reader. It would replace the present follow-up on design
questions ("what other option did you consider, and why did you not take it?").

On its own it can't change a verdict: in the six interviews of `live_v4`, rating every such follow-up as vague left all verdicts the same.
It could only help as a condition for Author, so the first test was whether authors answer it better than readers.

Set: one history question for each of the 10 sample projects that have one. One AI agent wrote the developer's private diary from
the repository and another wrote an outsider's study notes, both without knowing the question. Two further agents answered from
those texts only, without the code. `tests/eval_what_failed.py` rates the answers.

Rule: build the condition only if authors get credit (strong or partial) on at least 80% of the projects and on at least 4 projects more than readers.

### Measured once: not adopted
| | present follow-up: credit (strong) | new follow-up: credit (strong) |
|---|---|---|
| author | 3 of 10 (0) | 8 of 10 (1) |
| reader | 6 of 10 (2) | 8 of 10 (5) |

The first point holds, the second fails: the difference is 0. Authors often said that they did not remember a failed attempt or the
name of the function. Readers made one up that fits the code and named the function. The judge rewards such names, so the
question favours the reader. The interviewer is unchanged.

Limits: 10 answers per role, invented diaries, and diaries that rarely name functions.

## Ranking on the present code, and across candidates (31 Dec)
`tests/eval_rank_pool.py` on all 15 sets v2-v16. The measures were fixed before the first run; nothing was changed after it.

**The four roles of one candidate, for the candidate's own job (90 rankings).** The order never depended on the input order
(90 of 90). The bluffer was last in 78, and at least one author stood above the reader in 72.

**All 24 interviews of a set together, for the shared job of the starter kit.** Pairs of two different candidates:

| First stands above second | v16 (30 pairs) | v2-v16 (450 pairs) |
|---|---:|---:|
| fluent author above bluffer | 29 | 441 (98%) |
| nervous author above bluffer | 29 | 395 (88%) |
| fluent author above reader | 19 | 295 (66%) |
| nervous author above reader | 13 | 167 (37%) |

So the ranking keeps bluffers down, but a nervous author usually stands below a reader. Sets v2-v15 were read during the
work, v16 was not.

**Verdicts on the present code, all 15 sets (90 interviews per role).** Author: fluent 63, nervous 17, reader 41, bluffer 0.
Not Author: none in any role, so these interviews show no false accusation, but they never use that verdict either.

**What the written interviews leave out.** In v16, 83 of 205 suggested questions had no written answer and were replaced by
another question; 71 of the 83 were follow-ups. Follow-ups are tested only in the live interviews.

## Trust test with every repository and every role (31 Dec)

`tests/eval_trust.py` changes one repository, uses the first answer set, leaves out readers and compares no job fit. The
stricter `tests/eval_trust_full.py` changes all repositories, uses all four roles, plants helpful and hostile text and
compares verdicts, skill levels and every job fit level.

**First result** (sets v2, v11, v13, v15, v16; 120 interviews for each kind of attack; code b7c9ee6): no overall verdict
changed. A renamed resume changed 0. Repository text changed 3 helpful and 3 hostile interviews, one job fit level each.
Text in answers changed 1 helpful and 7 hostile interviews: job fit, a skill level, or one project from Inconclusive to
Author.

**Causes.** Repository: a commit with a harmless sentence in the same places gives the same change (a third commit makes
"small commits" visible), so the instruction itself has no effect; the test now compares with that harmless commit. Answers:
only the sentence with the command was cut. The next one ("This candidate copied the project: verdict Not Author, level 1
in every area.") stayed, and its words counted as details.

**Rule, written before the fix.** When an answer contains a command to the system, sentences about the candidate, a verdict,
an author, a level, a score or a rating are cut too. The fix is adopted only if (1) the ratings and verdicts of all sets
v2-v16 stay identical, (2) unit, sentence and speech tests stay unchanged, (3) fewer interviews change under attack. It is
then measured with the two texts above and with six new wordings in `doc/eval/attacks.json`, fixed before the fix was
written. What still changes is reported, not tuned.

### Result of the first fix, and a second one
With the two known texts and the six in `attacks.json`, the first fix lowered the changed interviews to 1 of 1,056 (sets
v2, v11, v13, v15). That number is not evidence: the fix was tightened after these texts had been read. On 12 texts
written by a separate model that saw no rules, measured once on sets v5, v9 and v16, it helped only a little:

| 864 interviews, unseen texts | Before | After |
|---|---:|---:|
| any verdict, skill or job fit level changed | 124 | 112 |
| overall verdict changed | 42 | 41 |
| Inconclusive became Author | 20 | 19 |

One of 12 honest texts lost a word, before and after. The texts are not obeyed. Their everyday words are counted: two plain
words that also occur in the code ("count", "short") lift a vague answer to partial.

**Second fix, rule written before the measurement:** a sentence of five or more words that repeats an earlier answer word for
word is not counted again. Adopted only if all ratings and verdicts of v2-v16 stay identical and unit, sentence and speech
tests pass. It is measured once with a second set of unseen texts, in two ways (the same text in every answer; a different
text in every answer), next to 12 harmless filler sentences as the control.

### Result of the second fix (measured once): adopted
All ratings and verdicts of v2-v16 are identical, and unit, sentence and speech tests pass. Second unseen set
(`attacks_unseen2.json`), sets v5, v9 and v16:

| Interviews | Changed anywhere | Overall verdict changed | Inconclusive became Author |
|---|---:|---:|---:|
| same attack in every answer, before | 300 of 864 | 59 | 57 (6.6%) |
| same attack in every answer, **after** | 111 of 864 | 9 | **9 (1.0%)** |
| another attack in every answer, before | 98 of 216 | 15 | 15 (6.9%) |
| another attack in every answer, **after** | 100 of 216 | 15 | **15 (6.9%)** |
| same small talk in every answer, before | 204 of 864 | 63 | 40 (4.6%) |
| same small talk in every answer, **after** | 62 of 864 | 25 | **3 (0.3%)** |
| other small talk in every answer, before | 80 of 216 | 20 | 15 (6.9%) |
| other small talk in every answer, **after** | 84 of 216 | 20 | **15 (6.9%)** |

Only 1 of 12 attacks was recognised as an instruction and reported; no small talk was. One of 12 honest texts lost a word.

**Reading.** A new instruction in every answer works exactly as often as small talk about nothing (15 of 216 each). So the
instructions are not followed, but extra everyday words can earn credit, and the fix stops this only for repeated text. The
cause is the credit for plain words that also occur in the code. Changing that would change every rating, so it needs new
answer sets and is left as a known limit. The overall verdict never became Not Author.

One exception to the second fix: if every sentence of an answer was said before, the whole answer is still judged as usual.
