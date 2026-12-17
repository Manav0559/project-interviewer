# Candidate search (optional feature)

Runs separately from the interviews and is the only part that uses the internet. The interviewer never imports it.

```bash
python3 -m bonus.candidate_search bonus/examples/job_backend_intern.md --out out/   # GITHUB_TOKEN optional
python3 -m bonus.candidate_search bonus/examples/job_vague.md --out out/            # refused, with the reasons
python3 bonus/tests/test_candidate_search.py                                         # offline tests
```

Steps, thresholds and the data kept are described in the docstring of `bonus/candidate_search.py`.
Output: `candidates.json` and `candidates.md` (public profile link, repository, requirements shown with links, reasons).
No e-mail address, real name or location is collected or stored.

`bonus/examples/live_run_summary.md` gives the counts of one live run; its full output, which names real accounts,
is not kept in this repository.
