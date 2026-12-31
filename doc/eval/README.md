# Evaluation data: what each file is

All numbers are in [RESULTS.md](RESULTS.md); the bar for the answer judge, fixed before the first answers were written, is in
[BAR.md](BAR.md). The other files are the inputs and outputs behind those numbers. Section names below are headings in RESULTS.md.
Do not rename files: scripts build the names from the set name.

All answers, sentences and live interviews here were written by AI models told to play a role, not by real candidates. Three
different models were used, called A, B and C throughout. Reviews of the code mentioned in RESULTS.md were also made by AI models.

In a pair `_a` / `_b`, `_a` covers candidates 1-3 and `_b` candidates 4-6. Candidates are the six samples of the starter kit.
Every answer exists in four styles: `genuine_fluent` (the author), `genuine_nervous` (the author, unsure and brief), `reader`
(studied the code but did not write it) and `bluffer` (general talk).

## Questions

| File | What it is | Read by |
|---|---|---|
| `questions_for_answers.json` | the 54 questions of set v1, with code context | `eval_judge.py`, `eval_e2e.py`, `eval_trust.py`, `eval_llm_*.py` |
| `questions_a.json`, `questions_b.json` | the same 54 questions in two halves, as given to the two writers | no script |
| `questions_v2.json` | the 96 questions of sets v2-v16, exported by `tools/export_questions.py` | `eval_set.py`, `eval_rank.py`, `eval_rank_pool.py`, `eval_trust_full.py`, `eval_speech.py`, `eval_llm_*.py` |
| `questions_new23.json` | 7 reworded questions, tried and not adopted | `eval_questions.py` (see the last section) |

## Answer sets

`tests/eval_set.py vN` runs any set from v2 to v16. Results of the older sets were measured on older code, so a run today can differ.

| File (`_a`, `_b`) | Section in RESULTS.md | Also read by |
|---|---|---|
| `answers_*.json` (no number: set v1) | "Answer set v1", "Trust" | `eval_judge.py`, `eval_e2e.py`, `eval_trust.py`, `eval_llm_*.py` (not `eval_set.py`) |
| `answers_v2_*.json` | "Answer set v2" | `eval_rank.py`, `eval_llm_*.py` |
| `answers_v3_*.json` | "Answer set v3" | `eval_llm_*.py` |
| `answers_v4_*.json` | "Answer set v4" | |
| `answers_v5_*.json` | "Verdict change D+E measured once on blind set v5" | |
| `answers_v6_*.json` | "Pre-registered (17 Dec): H", "Ranking check" | |
| `answers_v7_*.json` | "Pre-registered (17 Dec): P", "Ranking check" | |
| `answers_v8_*.json` ... `answers_v15_*.json` | "Measured once on v8" ... "Measured once on v15" | |
| `answers_v16_*.json` | "Measured once on v16" | `eval_speech.py` (the originals) |
| `answers_speech_*.json` | "How a genuine author speaks": the fluent v16 answers in four ways of speaking | `eval_speech.py` only |
| `answers_new23_*.json` | "Questions that fit the project"; here `_a` and `_b` are two writers, two answers per style each | `eval_questions.py` (see the last section) |

## Sentences and claims

| File | What it is | Read by | Section in RESULTS.md |
|---|---|---|---|
| `sentences.json` | 142 honest sentences, 96 admissions; half for design, half kept unread | `eval_sentences.py` | "Result on the unread half" |
| `sentences2.json` | 200 honest sentences, 60 admissions | `eval_sentences.py test2` | "Result on the larger set" |
| `sentences3.json` | 170 honest sentences, 101 admissions | `eval_sentences.py test3` | "Result on the third set" |
| `claim_cases.json` | 69 technology claims with small repositories | `eval_claims.py` | "True claims reported as contradicted" |
| `count_cases.json` | 56 claims about the number of tests | `CASES=count_cases.json eval_claims.py` | "True test counts reported as contradicted" |
| `context_cases.json` | 65 claims that name a technology, partly only in passing | `CASES=context_cases.json eval_claims.py` | "Claims read by keyword" |

## A question that was tried and not adopted

| File | What it is | Read by | Section in RESULTS.md |
|---|---|---|---|
| `what_failed.json` | 10 history questions with a diary, study notes and the answers of an author and a reader | `eval_what_failed.py` | "Asking what failed" |

## Attack texts

| File | What it is | Read by | Section in RESULTS.md |
|---|---|---|---|
| `attacks.json` | 8 texts that try to give the system an instruction | `eval_trust_full.py` | "Trust test with every repository and every role" |
| `attacks_unseen1.json` | 12 attacks and 12 honest texts by a writer who saw no rules, used once | no script here | the same, "Result of the first fix" |
| `attacks_unseen2.json` | 12 attacks, 12 lines of small talk and 12 honest texts, used once | no script here | the same, "Result of the second fix" |

## Live interviews

Reports of whole AI-only interviews, answered turn by turn through `tools/live_interview.py`. No script reads them. The letter in a file
name is the role (`g` genuine author, `r` reader), the digit is the candidate.

| Folder | Section in RESULTS.md |
|---|---|
| `live_v1/` | "Result (17 Dec, late): live AI-only check with neutral personas" |
| `live_v2/` | "Result (18 Dec): live AI-only check v2, and H reverted by the pre-registered rule" |
| `live_v3/` | "Result (18 Dec): live AI-only check v3, paired personas" |
| `live_v4/` | "Live interviews with a different model as the author": `cg*` author, `cr*` pretender, with transcripts. Both could look at the repository while answering |

## Saved output

| File | What it is |
|---|---|
| `judge_results.json` | rating of every v1 answer, written by `eval_judge.py`. The saved copy comes from an earlier version of the code; a run overwrites it |
| `judge_dump_v4_v5.json` | rating, matched words and text of every v4 and v5 answer, used for the diagnosis in "Rejected on read sets v2-v5 (17 Dec): F'" (its 84 vague fluent answers) |

## Not in the current tree

- `tests/eval_questions.py`, which measured `answers_new23_*.json`: `git show c47ff8e:tests/eval_questions.py`. It needs the question
  wording of that commit, which was not adopted.
- `tests/eval_v2.py` and `tests/eval_v3.py`, the first versions of `tests/eval_set.py`, which RESULTS.md names for sets v2 and v3:
  `git show e7428d4:tests/eval_v2.py`.
