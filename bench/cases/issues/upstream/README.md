# Upstream material for the `issues` case

Everything in this folder comes from [scikit-learn-contrib/category_encoders](https://github.com/scikit-learn-contrib/category_encoders)
(BSD 3-Clause, see `LICENSE-category_encoders.md`), unchanged:

- `I<issue>/test_*.py.txt`: the test file as of the merge commit of the pull request that fixed the issue.
  The `.txt` suffix keeps pytest and ruff of this repo away from them; `check.py` copies them into the workspace.
- `I<issue>/upstream-fix.diff`: the source part of that pull request, used to validate the check and as the
  reference for the blind judge. Agents never see it.
- `steps.json`: per step, the pull request, the issue, and the tests that must go from failing to passing
  (`f2p`) or keep passing (`p2p`), measured on `v2.11.1` with and without the upstream fix.

Selection rule, fixed before any session ran: pull requests merged between 2026-09-09 and 2026-11-24 whose
title is a bug fix, with a linked issue, touching `category_encoders/` and `tests/`, at most 60 source lines.
Nine matched; #567 (issue #566) was dropped because its tests do not fail on `v2.11.1` in the bench environment.
