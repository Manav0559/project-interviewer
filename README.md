# Project-grounded interviewer

Prepares an interview from a candidate's resume, repositories, build results and the job description; suggests one
question at a time, judges each answer against the question actually asked and the code, keeps live notes, writes a
final report with evidence, and ranks candidates interviewed for the same job. Works in copilot and AI-only mode.

- No model, no GPU, no network: everything is read from git and the given files. Same inputs give the same replies.
- Every evidence object is checked against the same rules as the harness before it is returned.

## Run

```bash
docker build -t submission .
python3 -m harness run --docker-image submission --candidate candidates/candidate_01   # from the starter kit folder
```

Class mode: `--class submission.py:MyCopilot`. Standard input/output without Docker: `--cmd "python3 submission.py"`.

## Tests (need the starter kit at ./kit or KIT_DIR)

| Script | What it checks |
|---|---|
| `tests/test_units.py` | unit tests for the judge, verdict rules, evidence, ranking and repository conventions |
| `tests/eval_set.py SET` | answer judge and full interviews on one answer set in `doc/eval/` (results in `doc/eval/RESULTS.md`) |
| `tests/eval_judge.py` | answer judge on independently written answers vs the pre-registered bar (`doc/eval/BAR.md`) |
| `tests/eval_e2e.py` | full AI-only interviews answered in four styles (fluent author, nervous author, code reader, bluffer) |
| `tests/eval_trust.py` | repository injection, renamed resume, injected answers: verdicts and levels must not change |
| `tests/eval_robust.py` | odd resume layouts, a large repository, hostile answers |
| `tests/eval_personas.py` | synthetic personas over all samples |
| `tests/claim_statuses.py` | status of every resume claim of the samples, compared with `tests/expected_claims.txt` (claim statuses are not verdict inputs, so answer sets cannot catch a change) |
| `tests/edge/make_edge.py` | builds nineteen odd-input candidates (single commit, binary files, non-UTF-8, a 50,000-line file, an unrelated author, a course admission, AI help with a part, team projects where a teammate fixes, refactors or moves the candidate's code, ...) for the harness; answer scripts beside it |
| `tools/live_interview.py` | one AI-only interview answered turn by turn from the command line (used for the live checks in `doc/eval/RESULTS.md`) |
| `tools/latency.py` | preparation time, time per suggestion, peak memory in Docker mode (writes `doc/LATENCY.md`) |

Layout: `interviewer/` (code), `doc/` (architecture, evaluation results, latency report), `tests/`, `tools/`.
