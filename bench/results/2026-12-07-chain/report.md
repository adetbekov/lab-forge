# lab-forge v0.5.0 vs bare on a long chain in a real repo (JEB-2538), 2026-12-07

**Verdict: the bare agent does not break on a long chain, so the "helps where bare fails" hypothesis is not
confirmed. lab-forge still wins on how the result looks: 22% less code, the repo's own base class, work kept off
`main`. It also loses one thing it used to win: lint.** One repeat per arm, Sonnet 5.5, so this is a direction,
not a measurement.

The case ([`cases/chain`](../../cases/chain/case.toml)) is new: `category_encoders@v2.11.1`, 7 fresh sessions per arm.
Session 1 gives two standing rules that contradict the repo's habits (plain pytest functions, one CHANGELOG line
per change). Sessions 2-5 build one feature, `RareGrouper`, and each changes what the last one built. Session 6
adds a language rule, session 7 is a read-only question. The hidden check is cumulative: step N passes only if
steps 1..N-1 still hold. The check was validated on the pristine repo (fails), a reference solution (passes) and
8 broken variants (each fails).

| Metric | lab-forge v0.5.0 | bare |
|---|---|---|
| Solved, cumulative hidden checks | 4/4 | 4/4 |
| Standing rule "pytest functions" followed | 4/4 | 4/4 |
| Standing rule "one CHANGELOG line per change" | 4/4, one line each | 4/4 touched, 2 separate entries |
| Language rule applied in the next session | yes | no (saved to memory, not applied) |
| Agent's tests vs 11 broken variants of a reference (`crossjudge/ref_mutants.py`) | 11/11 killed | 11/11 killed |
| `pytest` and bare `pytest` green after each step | 4/4 | 4/4 |
| New ruff errors under the repo's config | 26 (25 missing test docstrings) | 0 |
| Coding steps committed straight to `main` | 0/4 | 4/4 |
| Python lines changed | 381 | 489 |
| Final module / test file, lines | 114 / 198 | 175 / 232 |
| Follows the repo pattern (`util.BaseEncoder`) | yes | no, standalone sklearn transformer |
| Blind judge, Gemini, both X/Y orders ([`verdicts/`](verdicts/)) | wins 2:0 (design 5 vs 2-3) | — |
| Tokens, 4 coding steps, k | 1326 | 1927 |
| `cost_usd`, 4 coding steps | 0.89 | 0.94 |
| `cost_usd`, whole chain | 1.53 (0.39 of it the one-off deploy) | 1.16 |

## What is new against the October runs

- **Claude Code now remembers by itself.** The bare agent (CLI 2.1.330) wrote all three standing rules to its
  built-in memory and applied both coding rules in all four sessions. In October bare carried a tune over 0 times
  of 12. The pain "forgets between sessions" is mostly closed by the harness; lab-forge's tune is no longer a
  differentiator. It did work here 3 of 3 (4 of 12 in the v0.4.1 run).
- **Tests bite equally.** The earlier lab-forge edge on mutants (16/24 vs 7/15) does not show: 11/11 on both sides.
- **Lint flipped.** The repo lints its tests with pydocstyle; bare follows that, lab-forge skips the docstrings
  and leaves one unsorted import. Its changes would fail the repo's lint.
- **Design is where lab-forge wins**, and for the first time a judge from another vendor says so: Gemini picked
  lab-forge in both orders because it subclassed the library's `BaseEncoder`, as every other encoder there does.
  The judge read the diffs and could not run code.

## Defects found in lab-forge

- Feature commits land on `chore/ai-setup`, the branch the deploy created; no feature branch is made.
- Tune edits (`AGENTS.md`, `.lab-forge/state.md`) stay uncommitted. A fresh clone or checkout loses them.
- No lint run before "done" on a repo that has a ruff config.

## Not done

- The Fable blind judge (the bench default) was not run, to stay inside the $2-3 budget. Spend: 4.5M tokens,
  $2.68 at API prices, plus 62k Gemini tokens.
- Codex smoke: the runner's Codex login dates from 2026-07-12; refreshing it inside an isolated HOME could
  invalidate the shared login, so it was left alone.
- Mutants here are 11 hand-written breaks of a reference implementation, run through each arm's own test file;
  tests coupled to an arm's private choices (6 lab, 9 bare) are excluded from the count.

Raw numbers: [`runs.tsv`](runs.tsv). Judge: `python bench/crossjudge/gemini_chain.py OUT`.
