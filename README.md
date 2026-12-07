<p align="center">
  <img src="docs/assets/header.webp" alt="lab-forge — agent skill for data scientists" width="100%">
</p>

<p align="center">
  <a href="https://github.com/adetbekov/lab-forge/tags"><img src="https://img.shields.io/github/v/tag/adetbekov/lab-forge?label=version" alt="version"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue" alt="license MIT"></a>
  <a href="https://agentskills.io"><img src="https://img.shields.io/badge/format-Agent%20Skills-8a2be2" alt="Agent Skills"></a>
  <img src="https://img.shields.io/badge/agents-Claude%20Code%20%7C%20Codex%20%7C%20Cursor%20%7C%20Copilot-555" alt="agents: Claude Code, Codex, Cursor, Copilot">
  <a href="https://github.com/adetbekov/lab-forge/actions/workflows/tests.yml"><img src="https://github.com/adetbekov/lab-forge/actions/workflows/tests.yml/badge.svg?branch=main" alt="tests"></a>
</p>

**lab-forge sets up your coding agent for data science and ML repos, so that what it hands back is something
you can merge.**

A plain coding agent usually solves the task. What it hands back is another matter: commits on `main`, more
code than the fix needs, its own patterns where your repo already has one. lab-forge installs a short set of
rules, a few skills and a guard once, then stays out of the way.

## Proof

Eight real bugs from the [category_encoders](https://github.com/scikit-learn-contrib/category_encoders) tracker,
all fixed upstream after the version the agents worked on. Each agent got the issue text, verbatim, in a fresh
session. A bug counts as resolved when the maintainers' own tests for that fix pass and none of their other tests
break. Sonnet 5.5, one run per column ([report](bench/results/2026-12-07-real-issues/report.md)).

| | lab-forge 0.5.1 | lab-forge 0.5.0 | bare agent |
|---|---|---|---|
| Resolved, maintainers' tests | 8/8 | 8/8 | 7/8 |
| Bugs won before a blind judge from another vendor (Gemini) | not judged | 5 | 2, 1 tie |
| Commits made straight to `main` | 0/8 | 0/8 | 8/8 |
| New lint errors under the repo's own config | 2 | 11 | 6 |
| Source lines changed (the maintainers: 69) | 70 | 67 | 65 |
| Cost of the eight bugs | $1.30 | $1.13 | $1.13 |

A second run built one feature over four sessions in the same repo, with two standing rules given once
([report](bench/results/2026-12-07-chain/report.md)). Both agents met every requirement. lab-forge wrote 22%
less code and built on the library's own base class where the bare agent wrote a standalone one; the same
outside judge picked lab-forge in both orders.

### Where it is not better

- The bare agent resolves almost everything too. One bug separates 8 from 7, and each column is a single run:
  read these numbers as a direction, not a measurement.
- Setup costs about $0.35 per repo, once. 0.5.1 costs $0.16 a bug against $0.14, because it now runs the repo's
  linter before it says "done".
- Remembering a standing rule between sessions is no longer something the bare agent lacks: Claude Code saves
  it to its own memory.
- It keeps work off `main`, but does not yet open a new branch for each task.

Earlier runs on six synthetic DS/ML projects, with every version since 0.1: [`bench/`](bench/README.md).

## Quick start

**Claude Code**: install it as a plugin, updates come with `claude plugin update lab-forge@lab-forge`.

```
/plugin install lab-forge --marketplace adetbekov/lab-forge
```

**Any other agent**: the skill lives in `skills/lab-forge/` in the [Agent Skills](https://agentskills.io) format.
Copy that folder, or let the [skills CLI](https://skills.sh) place it: `npx skills add adetbekov/lab-forge`.

| Agent | Copy `skills/lab-forge` to |
|---|---|
| Claude Code (without the plugin) | `~/.claude/skills/` (all projects) or `.claude/skills/` (one repo) |
| GitHub Copilot (VS Code) | `.github/skills/` or `.claude/skills/` |
| Codex and other `AGENTS.md` agents | `.agents/skills/` |
| Cursor | `.cursor/skills/` |

Then tell the agent:

> set up lab-forge for this project

To upgrade a machine set up by an older version, check the diff first, then apply it (a backup is made):

```bash
python skills/lab-forge/scripts/upgrade.py --dry-run
python skills/lab-forge/scripts/upgrade.py --apply
```

Versions are semver, tagged `v<version>` on `main`, listed in [`CHANGELOG.md`](CHANGELOG.md).

## What it installs

- `~/.lab-forge/`: about 50 lines of working rules, loaded in every session. A protected core (branch first,
  do only what was asked, sound validation for every fitted step, check before "done") and defaults you can
  override.
- In the repo: `AGENTS.md` with the project's own facts and commands (37 lines in the run above), a one-line
  `CLAUDE.md` that imports it, five small skills (self-review, grill, task intake, experiment, PR description)
  and three commands.
- A guard hook that blocks edits on `main` and to the protected rules. `--no-hooks` skips it.

Nothing leaves the machine unless you turn on the optional decision hooks with your own endpoint and key.
`python skills/lab-forge/scripts/install_global.py uninstall` takes its blocks, hooks and skill links back out of
your agent's files.

## How it works

- **Core, defaults, profile.** One rule set per machine: a short core (30 lines at most), defaults, and a
  profile (classic ML or LLM agents) copied into the repo `AGENTS.md`. Each repo keeps only its own facts;
  other agents get a pointer, not a copy.
- **Protected core.** The core and profile blocks change only through install or upgrade. Tune refuses phrases
  that would weaken a core rule.
- **Done means checked.** Before "done", the agent runs the task's entry point, checks that every file, key and
  metric the task names is there, and runs the repo's linter on what it changed.
- **Tune.** Say "fewer tests" or "пиши короче" once. The agent writes one override line, shows the diff, and
  `undo` reverts it.
- **Upgrade.** `upgrade.py` moves an older install to the current engine and keeps your edits. A second run
  prints "up to date".

Design and trade-offs: [`docs/architecture.md`](docs/architecture.md).

## Links

- [Bench](bench/README.md): how every change is measured, and all past results.
- The `grill` skill builds on `grill-me` from [mattpocock/skills](https://github.com/mattpocock/skills) (MIT).
- License: [MIT](LICENSE).
