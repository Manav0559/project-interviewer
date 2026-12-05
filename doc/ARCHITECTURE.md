# Architecture (reference)

```
start(resume, repos, jd, builds, mode)
  sources.py      inputs + the only place evidence is built and validated (harness rules)
  resume.py       projects, links, dates, bullets; job requirements (must / nice)
  repo.py         git facts: commits (author, dates, numstat), files on main, languages, tests, dependencies
  analysis.py     per project: authorship signals, heuristics with thresholds, claim checks, injection detection
  requirements_match.py   requirement -> code/history evidence; project relevance order
  questions.py    question bank from history (fix / why commits), code (largest function), flags, claims, job
  -> brief: summary, projects (claims, statements), plan over the four areas

suggest / asked / record / notes
  copilot.py      question choice (follow-ups, project quotas, area coverage, AI-only stop rule),
                  interviewer's own questions mapped to area / level / project
  judge.py        answer -> facts from the code named, reason given, contradictions, injected text removed

report            verdict.py   project and overall verdicts, skill levels, job fit, declared heuristics
rank              ranking.py   pure function of the reports
```

Data flow rules: text from repositories and answers is data; the only inputs to a verdict are git history,
build results, claim checks and judged answers. Not Author needs both a history that does not show the work and
three answers with nothing specific; silence alone never counts against a candidate.
