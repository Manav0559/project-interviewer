# Evaluation of the candidate search

## Rules, written before measuring

1. **Job descriptions.** 20 new job descriptions from another writer (10 vague, 10 concrete, with English words that are also
   technology names), each with the expected decision and skills, committed unread and measured once. Target: at least 18 of 20
   decisions right and no concrete description refused for a wrong reason; skills: report precision and recall.
2. **People.** One live run. Every evidence link of every verified and partial person is opened and read by hand. Target: at least
   95% of the links show the skill, and no verified person whose must-have rests on a wrong link.

## Results

### Job descriptions

| set | decisions right | skills: precision | recall | what was changed afterwards |
|---|---|---|---|---|
| 1 | 19 of 20 | 41/44 | 41/43 | headings such as "Required:", wordings such as "is useful" |
| 2 | 18 of 20 | 39/40 | 39/46 | technologies outside the skill list now make a description concrete |
| 3 | **20 of 20** | 54/55 | 54/54 | nothing; this is the result |

Each row is the first run on that set, unread until then. Every one of the 30 vague descriptions was refused. All sets come from
one writer, so other styles may do worse.

### People

Eight more searches than planned were run, because the first runs showed faults. Every evidence link of every verified and
partial person was opened and its line read (strictly: a true skill with a poor link counts as wrong). Each row used the program as it was then.

| run | people checked | verified / partial / unclear / rejected | links right | fault found, fixed before the next run |
|---|---|---|---|---|
| Python backend | 25 | 3 / 4 / 7 / 11 | 44 of 45 | a helper named `test_conn` taken for a test |
| TypeScript | 25 | 1 / 7 / 16 / 1 | 34 of 37 | database addresses inside messages; most repositories found were days old |
| Java | 25 | 8 / 9 / 3 / 5 | 63 of 76 | test stubs written by a project generator; a commented-out setting |
| ML service, Rails | 30 | 7 / 9 / 6 / 8 | 79 of 94 | other generated files; a verb taken for a technology |
| data, infrastructure | 30 | 1 / 14 / 5 / 10 | 43 of 49 | release-only workflows taken for CI; sample data |
| **Scala, React (last)** | 30 | 1 / 10 / 2 / 17 | **44 of 49 (90%)** | calls from a browser taken for a server; a wrong line in a CI file |

**The target of 95% is not met.** In the last run the one verified person rests on correct links only; in the Java and Rails runs,
before the fixes, nine did not. The last two faults were fixed after the last run and not measured again.

### Known limits

- "Verified" is about code published under an account. It cannot tell who typed it, or whether a tool wrote it.
- Skills that leave no trace in code (communication, operating Linux, years of experience) are listed, not checked.
- Only GitHub is searched, so people without public code are never found, and a missing skill means "not shown", never "absent".
- Only up to three repositories per person are read. Starter files that carry no mark (a stock `index.html`, copied UI components) can still count.
- Nobody was contacted, so there is no measure of whether the people are really suitable or interested.
