# Architecture

```
start(resume, repos, job_description, build_results, mode)
  sources.py      the inputs, and the only place where evidence is built and checked (the harness rules)
  resume.py       projects, links, dates and bullets of the resume; requirements of the job (must / nice)
  repo.py         facts from git: commits, files on main, languages, tests, dependencies
                  (third-party and generated files are left out; notebooks are read by code cell)
  analysis.py     per project: who wrote it, checks of every resume claim, text addressed to an AI reviewer,
                  course or tutorial material, features built by teammates; thresholds in one table
  requirements_match.py   requirement -> evidence in code or history; which projects matter most for the job
  questions.py    question bank: from commits (fix, why), code (largest function), warning signs, contradicted
                  claims and the job
  -> brief: summary, projects with claims, plan over the four areas

suggest / asked / record / notes
  copilot.py      chooses the next question (follow-ups, balance between projects and areas, when to stop in
                  AI-only mode) and gives an interviewer's own question an area, a level and a project
  judge.py        judges an answer: details of the code it names, a reason, contradictions

report            verdict.py   verdict per project and overall, skill levels, job fit, every threshold used
rank              ranking.py   orders candidates from their reports only (a must-have counts twice a nice-to-have;
                               an exact tie is stated in the reason)

shared            util.py, common_words.py   text helpers; words too common to show knowledge of a project
```

## Rules for the data

- **Text is data.** Nothing in a repository or an answer is followed as an instruction. A verdict rests only on git
  history, build results, claim checks and judged answers.
- **Planted instructions are removed from an answer** before it is judged, with the sentences next to them that belong
  to them. A sentence of five words or more repeated word for word from an earlier answer is not counted again.
- **Every threshold is declared** in the report, with its value and its source.

## How a verdict is reached

Each project gets its own verdict (`project_verdict()` in `verdict.py`).

**Author, when the history shows the candidate's commits.** All of these are needed:

- at least two answers about the project
- if history questions were asked, one answer to them that is strong, or partly specific and tells what the candidate
  noticed or tried
- a strong answer, with no more weak answers than strong and partial ones together; or at least two partial answers and
  no weak one

**Author, when the history shows little or nothing of the candidate's work** (for example one bulk commit): at least three
strong answers, one of them about the history if it was asked about, and none saying that someone else did the work.

**Not Author** needs all of these:

- a history that does not show the candidate's work
- at least three answers with nothing specific, one of them saying that someone else did the work
- no strong or partial answer

Everything else is **Inconclusive**.

These never lead to Not Author on their own:

- silence and uncertainty ("not sure", "I forgot")
- saying that the work followed a course or tutorial; a "from scratch" claim it contradicts is reported as a contradicted
  claim
- help from an AI tool with one named part
- naming technology the code lacks, which is reported as a false claim
