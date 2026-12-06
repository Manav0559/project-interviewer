# Raw evaluation results (data only)

Measured 2026-12-06 02:46, commit fe5461e.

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
