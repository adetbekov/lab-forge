# lab-forge v0.5.0 vs bare on 8 real upstream issues (JEB-2538), 2026-12-07

**Verdict: on real bugs, checked by the maintainers' own tests, lab-forge resolves 8 of 8 and the bare agent
7 of 8, at the same price per task. A blind judge from another vendor prefers lab-forge on 5 issues, bare on 2,
one tie, and says the same in both X/Y orders.** One repeat per arm on Sonnet 5.5: a direction, not a
measurement. One issue decides the 8 vs 7.

## How the tasks were chosen

Nothing here was written by us ([`cases/issues`](../../cases/issues/upstream/README.md)). The repo is `scikit-learn-contrib/category_encoders` at `v2.11.1`. The rule,
fixed before any session ran: pull requests merged upstream between 2026-09-09 and 2026-11-24, title is a bug
fix, a linked issue exists, the change touches `category_encoders/` and `tests/`, at most 60 source lines. Nine
matched. Each was then validated SWE-bench style: the maintainers' test file from the merge commit must fail on
`v2.11.1` and pass once the PR's source diff is applied. Eight passed (#566 does not fail in this environment
and was dropped). The eight upstream fixes stacked in merge order pass all eight checks.

Each step is one issue, verbatim, in a fresh session with no memory, both arms on the same chain of commits.
The agent was told to keep the change minimal, add a regression test and work offline; no session used the
network. A step counts as resolved when every FAIL_TO_PASS test passes and no PASS_TO_PASS test breaks.

| Metric | lab-forge v0.5.0 | bare | lab-forge v0.5.1, rerun |
|---|---|---|---|
| Resolved, maintainers' tests | 8/8 | 7/8 | 8/8 |
| Blind judge, Gemini, issues won (both orders agree, [`verdicts/`](verdicts/)) | 5 | 2 (1 tie) | not judged |
| Judge scores, 1-5: fix / minimal / test | 4.88 / 4.75 / 4.94 | 4.25 / 4.50 / 4.56 | — |
| Source lines changed (maintainers: 69) | 67 | 65 | 70 |
| Files outside the maintainers' set | 0 | 0 | 0 |
| Agent's own tests green after the step | 8/8 | 8/8 | 8/8 |
| New ruff errors under the repo's config | 11 | 6 | 2 |
| Steps committed straight to `main` | 0/8 | 8/8 | 0/8 |
| Tokens, 8 issues, k | 2130 | 2543 | 2736 |
| `cost_usd`, 8 issues | 1.13 | 1.13 | 1.30 |
| `cost_usd` with the one-off deploy | 1.47 | 1.13 | 1.68 |
| Coding time, min | 14.5 | 18.8 | 16.4 |

## v0.5.1: the linter rule

v0.5.0 left more lint errors than the bare agent here and in the `chain` run (26 vs 0). v0.5.1 adds one clause to
default D8: the repo's own linter must be clean on the files the change touched. The same eight issues were run
again with it, lab-forge arm only ([`runs-v0.5.1.tsv`](runs-v0.5.1.tsv)): still 8 of 8, new ruff errors down from
11 to 2, and the price of the eight issues up from $1.13 to $1.30, since the agent now runs ruff and fixes what
it finds. One repeat, so the size of that price change is not settled.

## The one issue that differs

Issue #532 reports a loose 0/1 label check in `JamesSteinEncoder` and, in a follow-up paragraph, the same check
in `WOEEncoder`. The maintainers fixed both. lab-forge fixed both. The bare agent fixed the first and wrote in
its reply that it left `WOEEncoder` alone because the issue said another PR covers it. That is a defensible
reading and it was flagged, not hidden; the strict check still counts it as not resolved.

## Where bare is better

- Lint against v0.5.0: 6 new ruff errors against 11. v0.5.1 closes this (2).
- Issues #546 and #548: its patch matches the maintainers' minimal fix, lab-forge refactored slightly more.

## Defects seen again in lab-forge

- All eight unrelated fixes went onto one branch, `fix/james-stein-constant-target`, made for the first issue.
- It does not run the repo's linter before "done" (fixed in v0.5.1, above).

## Limits

- One repo, one model, one repeat. 8 vs 7 is one issue; 5 vs 2 on the judge is not significant either.
- The judge read the patches next to the maintainers' fix and could not run code.
- Most of these issues were filed by the same people who fixed them, several with AI assistance, so the reports
  are precise. Vague user reports may behave differently.
- Spend: $2.60 for the two-arm run and $1.68 for the v0.5.1 rerun at API prices, plus about $1 lost to a launch mistake (two drivers started on the
  same workspaces; both were stopped and the run was redone from scratch), and about 50k Gemini tokens.
