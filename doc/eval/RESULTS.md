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

Pending: tests/eval_v2.py is frozen and runs once when the answers exist.
