# omni-builder

A Claude Code plugin for changing software in reviewed stages. You talk to one session, a lead.
It writes a master plan with you, then runs each step by spawning roles as subagents and reviewing
what each hands back before it may commit. There are two leads:

- **`arch`**, the architect, builds: features, fixes, mechanical changes.
- **`refactor-lead`** refactors a repository or part of it: it surveys the code for 88 smells with
  parallel read-only scouts, verifies their findings, plans the repair with you, and runs it.

| Role | Does | Never |
|---|---|---|
| arch | master plan, decision register, status page, every review | edits production source |
| refactor-lead | smell survey, refactoring plan, every review | edits production source |
| smell-scout | checks one portion of the code against a few smell groups | changes anything |
| coder | DETAIL: details a step into commit-sized groups. BUILD: makes a group's red tests green | edits the register or the status page |
| refactorer | PREPARE: reshapes code so a feature is easy. EXECUTE: resolves a group's smells | changes behaviour or an existing test |
| test-writer | RED: failing tests for new behaviour or a bug. CHARACTERIZE: passing tests that pin today's behaviour | touches production source |

## The loop

Per step, then per group. Every stage ends with the role's `READY`, the lead's review, and `FIX` or
`APPROVED`; the role commits only after `APPROVED`. Two `FIX` rounds at most, then the question goes
to you. Each step names a profile, which decides its stages:

| Profile | For | Stages |
|---|---|---|
| `feature` | new behaviour, contract changes | plan, prepare, red tests, build |
| `fix` | a bug with a known cause; the red test reproduces it | plan, red tests, build |
| `mechanical` | translations, renames, moves: no behaviour change | plan, build, on a cheaper model |
| `refactor` | the smells a refactoring plan lists | plan, characterization tests, refactor |

A role's report is a pointer, not evidence: the lead runs the suites, the checker and a mutation
sweep on the tree itself before any verdict.

## Install

From a clone or a marketplace:

```sh
claude plugin marketplace add <git-url-or-path-of-this-repo>
claude plugin install omni-builder@omni-builder
```

Or load it for one session without installing: `claude --plugin-dir <path-of-this-repo>`.

## Set up a project

Copy `templates/omni-builder.json` to the project's `.claude/omni-builder.json`
and fill it in. Either lead offers to do this with you on its first start.

| Key | What |
|---|---|
| `paths.master_plan` | the architect's master plan: one short entry per step, each with its profile |
| `paths.refactor_plan` | the refactoring lead's master plan |
| `paths.decisions` | the decision register; it wins over every plan and review |
| `paths.status` | the status page: current step, group, stage, round, live agent IDs |
| `paths.plans`, `paths.reviews` | where step plans and reviews are written |
| `paths.rule_files` | the project's rule files, read in full by every role and every review |
| `suites` | one command that runs every test suite and prints counts and failures |
| `checker` | a command that exits non-zero when the change breaks a rule a script can decide |

## Use

```sh
claude --agent omni-builder:arch            # to build
claude --agent omni-builder:refactor-lead   # to refactor
```

Tell the lead what you want, or ask it to resume: it reads the status page and says where the work
stands. The refactoring lead asks for the scope and tells you how many scouts the survey will spawn
before it starts. When a step closes, `/clear` is safe; the lead comes back from the status page.

## Conventions and the report gate

- **Conventions.** The `conventions` skill is preloaded into every role. It holds default code rules
  (expressions, function names and size, file size, folders, comments, Python typing). The
  project's own `CLAUDE.md` still reaches every role and wins where it differs.
- **Report gate.** A `PreToolUse` hook on `SubagentHandback` runs the project's `checker` when a
  role reports. While it fails, the report is sent back with the checker's output, up to five times
  per agent. It applies only to roles spawned in the background, which the leads do. The gate
  lowers how often a lead finds failures; the lead still runs the checker itself.
- **Smells.** The `smells` skill holds the 88 smells, merged from Fowler's *Refactoring* and
  Martin's *Clean Code*, as S1 to S88 in nine groups. Where a smell and a convention overlap, the
  convention's threshold wins.

## Requirements and limits

- Claude Code with plugin agents, preloaded skills and the `SubagentHandback` tool. Tested on
  2.1.332.
- `python3` on the `PATH`, for the gate.
- The roles share one working tree, so groups build one at a time.
- Verified: skill preload into a role, `${CLAUDE_PLUGIN_ROOT}` in agent and skill text, the gate
  denying and then accepting a report, the architect's `model` frontmatter applying under `--agent`.
  Not verified: how a long role behaves across its own context compaction, and the refactoring
  lead end to end.

## Development

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q -p no:cacheprovider tests
claude plugin validate .
```
