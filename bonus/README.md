# Candidate search (optional feature)

Runs separately from the interviews and is the only part that uses the internet. The interviewer never imports it.

```bash
GITHUB_TOKEN=... python3 -m bonus.candidate_search bonus/examples/job_backend_intern.md --out out/
python3 -m bonus.candidate_search bonus/examples/job_vague.md --out out/    # refused, with the reasons
python3 bonus/tests/test_candidate_search.py                                 # offline tests
```

Without a token GitHub allows 60 requests an hour, enough for a few people; the search then stops, says so and keeps what it has.

| file | what it does |
|---|---|
| `jobdesc.py` | refuses a vague description with the reasons, or extracts must-have and good-to-have requirements |
| `skills.py` | what each skill looks like in a job description and in source code |
| `github.py` | requests, rate limits, cache; reduces every answer before it is kept |
| `candidate_search.py` | search, verification, decision, report; its docstring lists the steps and thresholds |
| `EVALUATION.md` | how it was measured |

Kept about a person: account name, repository, counts, dates and links, for 7 days in the cache. Never a name, e-mail address or
location. Nobody is contacted. Output names real accounts, so it is not kept in this repository.
