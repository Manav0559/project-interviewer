# Pre-registered bar for the answer judge (written 6 Dec, before the answers were generated)

Test answers: 54 questions from the 6 sample candidates (top bank questions, 9 per candidate), each answered in
4 styles by models that did not see the judge or its expected terms (model A for candidates 1-3, model C
for 4-6; see `README.md` in this folder). Styles: genuine_fluent, genuine_nervous, reader, bluffer.

The deterministic judge passes if all of these hold:

| # | Check | Bar |
|---|---|---|
| 1 | genuine_fluent rated strong or partial | >= 80% |
| 2 | genuine_nervous gets the same rating as genuine_fluent on the same question | >= 85% of pairs |
| 3 | reader rated strong on history questions (fix, why, bulk, team, follow-ups of these) | <= 10% |
| 4 | bluffer rated strong | <= 5% |
| 5 | bluffer rated strong or partial | <= 15% |

If it fails: first widen expected facts (identifier parts, commit subject, nearby comments, README), then try a
small embedding model, and only then an LLM used as a constrained upgrade check.
