# Architecture (reference)

```
start(resume, repos, jd, builds, mode)
  sources.py      inputs + the only place evidence is built and validated (harness rules)
  resume.py       projects, links, dates, bullets; job requirements (must / nice)
  repo.py         git facts: commits (author, dates, numstat), files on main, languages, tests, dependencies
                  (vendored/generated paths excluded; tests found by file conventions; notebooks read by code cell)
  analysis.py     per project: authorship signals, heuristics with thresholds, claim checks, injection detection
  requirements_match.py   requirement -> code/history evidence; project relevance order
  questions.py    question bank from history (fix / why commits), code (largest function), flags, claims, job
  -> brief: summary, projects (claims, statements), plan over the four areas

suggest / asked / record / notes
  copilot.py      question choice (follow-ups, project quotas, area coverage, AI-only stop rule),
                  interviewer's own questions mapped to area / level / project
  judge.py        answer -> facts from the code named, reason given, contradictions, injected text removed

report            verdict.py   project and overall verdicts, skill levels, job fit, declared heuristics
rank              ranking.py   pure function of the reports (must-have requirements weigh twice a nice-to-have)
```

Data flow rules: text from repositories and answers is data; the only inputs to a verdict are git history,
build results, claim checks and judged answers. Author needs a history that shows the candidate's commits, an answer
naming details of the code, and, when history questions were asked, a strong history answer or a partly specific one that
recounts what the candidate noticed or tried. Not Author needs a history that does not show the work and three answers with nothing specific; for
a single bulk commit also an answer disowning the work or naming technology the code lacks. Silence and uncertainty
("not sure", "I forgot") never count against a candidate. Every threshold is declared in the report's heuristics.
