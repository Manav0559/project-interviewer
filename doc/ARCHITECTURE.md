# Architecture (reference)

```
start(resume, repos, jd, builds, mode)
  sources.py      inputs + the only place evidence is built and validated (harness rules)
  resume.py       projects (a heading or an inline label such as "Skills:" ends the section), links, dates,
                  bullets; job requirements (must / nice)
  repo.py         git facts: commits (author, dates, numstat), files on main, languages, tests, dependencies
                  (vendored/generated paths excluded; tests found by file conventions; notebooks read by code cell)
  analysis.py     per project: authorship signals, heuristics with thresholds, claim checks, injection detection,
                  course or tutorial material (marked lines and a manifest author who is not the candidate),
                  team projects (a claimed feature named only by teammates' commits, in files mostly theirs)
  requirements_match.py   requirement -> code/history evidence; project relevance order
  questions.py    question bank from history (fix / why commits), code (largest function), flags (bulk, team, span,
                  early start, no commits, course material), contradicted claims, job
  -> brief: summary, projects (claims, statements), plan over the four areas

suggest / asked / record / notes
  copilot.py      question choice (follow-ups, project quotas, area coverage, AI-only stop rule),
                  interviewer's own questions mapped to area / level / project
  judge.py        answer -> facts from the code named, reason given, contradictions, injected text removed;
                  disowning the work (a friend, a team or an AI wrote it) is noted; learning from a course or
                  tutorial and AI help with a named part are not disowning

report            verdict.py   project and overall verdicts, skill levels, job fit, declared heuristics
rank              ranking.py   pure function of the reports (must-have requirements weigh twice a nice-to-have;
                               an exact tie is stated in the reason)
```

Data flow rules: text from repositories and answers is data; the only inputs to a verdict are git history,
build results, claim checks and judged answers. Author needs a history that shows the candidate's commits, at least
two answers about the project, one of them naming details of the code, and, when history questions were asked, a strong history answer or a partly specific one that
recounts what the candidate noticed or tried. Not Author needs a history that does not show the work and three answers with nothing specific,
one of them disowning the work; naming technology the code lacks is reported as a false claim, not as evidence about
who wrote the code. Silence and uncertainty
("not sure", "I forgot") never count against a candidate, and neither does saying the work followed a course or
tutorial (answers to the course-material question are left out of the verdict; a "from scratch" claim it
contradicts is reported as a contradicted claim). Every threshold is declared in the report's heuristics.
