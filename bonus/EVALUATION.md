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
| Scala, React | 30 | 1 / 10 / 2 / 17 | 44 of 49 (90%) | calls from a browser taken for a server; a wrong line in a CI file |
| Go, PostgreSQL, Vue (21 Dec) | 30 | 4 / 8 / 3 / 15 | 68 of 81 (84%) | health, metrics, root and WebSocket routes, and routes in test servers, taken for REST work (7 of 12 REST links); database addresses in CI files and tests taken for PostgreSQL work (3 people) |
| **Rust, PostgreSQL, Redis (last, 21 Dec, after review)** | 30 | 3 / 11 / 1 / 15 | **95 of 126 (75%)** | Rust keeps tests inside source files (`#[cfg(test)]`), so addresses and routes in them were taken for work (about 20 links); the heading word "Remote" read as a technology (4); hello, benchmark and JSON-RPC routes taken for REST (4) |

**The target of 95% is not met.** The last run was made to measure the two fixes before it; their faults did not come back, but new ones
showed up, and three of the four verified people rest on a wrong REST or PostgreSQL link (by the strict rule; their code
likely shows the skill elsewhere). Its faults were fixed after the run and are not measured again. Rerunning the same, already
read search with the fixes cut the wrong REST and PostgreSQL links of verified and partial people from 10 to 3 (a root page written
`/{$}`, a route in a WebSocket folder, an address shown as a form placeholder); those three were then fixed too. This is a check
on a set already read, not a measurement.

**One more measurement, written before it is run (21 Dec):** the code after an AI review of those fixes (a WebSocket word or a placeholder
elsewhere on the line, and folders such as `latest/` or `contest/` taken for test folders, were fixed first). One search on a stack not searched
before (Rust, PostgreSQL, Redis, REST), 30 people, every link of every verified and partial person opened and judged by the same strict rule,
the judgment kept link by link. The result is recorded whatever it is, and nothing found in it is measured again.

Result: **75%, worse than the run before**, and all three verified people rest on at least one wrong link. The earlier fixes held (no
probe route, CI address or placeholder among the wrong links), but a language that keeps its tests inside source files defeats the test-file
rules. The faults are fixed afterwards and **not measured**. The rate depends strongly on the stack searched (75% to 98% over
seven runs), so a single figure for the feature would mislead; the strict per-link judgments are kept outside the repository because they name accounts. A rerun of the same (read) search with these fixes
showed no test-module, benchmark or "Remote" link left; still wrong there: a Rust file named `tests.rs` (fixed too), library calls written
inside a string that shows example code, and a project's own module named `postgres` taken for the library (both kept as limits).

### Known limits

- "Verified" is about code published under an account. It cannot tell who typed it, or whether a tool wrote it.
- Skills that leave no trace in code (communication, operating Linux, years of experience) are listed, not checked.
- Only GitHub is searched, so people without public code are never found, and a missing skill means "not shown", never "absent".
- Only up to three repositories per person are read. Starter files that carry no mark (a stock `index.html`, copied UI components) can still count.
- Nobody was contacted, so there is no measure of whether the people are really suitable or interested.
