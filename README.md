# arch-builder-workflow

A Claude Code plugin for building software in reviewed stages. You talk to one session, the
architect. It writes the master plan with you, then runs each step by spawning three roles as
subagents and reviewing what each hands back before it may commit:

| Role | Does | Never |
|---|---|---|
| architect | master plan, decision register, status page, every review | edits production source |
| builder | DETAIL: details a step into commit-sized groups. BUILD: makes a group's red tests green | edits the register or the status page |
| refactorer | reshapes the code so the group's change is easy | changes behaviour or an existing test |
| test-writer | writes the group's failing tests, as strict expected failures | touches production source |

## The loop

Per step, then per group. Every stage ends with the role's `READY`, the architect's review, and
`FIX` or `APPROVED`; the role commits only after `APPROVED`. Two `FIX` rounds at most, then the
question goes to you.

1. **Step plan**: a builder in DETAIL mode.
2. **Refactor**: the refactorer prepares the code.
3. **Red tests**: the test writer pins the group's behaviour.
4. **Build**: a fresh builder turns the red tests green.
5. **Outcome review**: the architect re-runs everything itself, then approves the commit.

Each step of the master plan names a profile, which decides the stages and the review:

| Profile | For | Stages |
|---|---|---|
| `feature` | new behaviour, contract changes | 1 to 5 |
| `fix` | a bug with a known cause; the red test reproduces it | 1, 3, 4, 5 |
| `mechanical` | translations, renames, moves: no behaviour change | 1, 4, 5, on a cheaper model |

A role's report is a pointer, not evidence: the architect runs the suites, the checker and a
mutation sweep on the tree itself before any verdict.

## Install

From a clone or a marketplace:

```sh
claude plugin marketplace add <git-url-or-path-of-this-repo>
claude plugin install arch-builder-workflow@arch-builder-workflow
```

Or load it for one session without installing: `claude --plugin-dir <path-of-this-repo>`.

## Set up a project

Copy `templates/arch-builder-workflow.json` to the project's `.claude/arch-builder-workflow.json`
and fill it in. The architect offers to do this with you on its first start.

| Key | What |
|---|---|
| `paths.master_plan` | the master plan: one short entry per step, each with its profile |
| `paths.decisions` | the decision register; it wins over every plan and review |
| `paths.status` | the status page: current step, group, stage, round, live agent IDs |
| `paths.plans`, `paths.reviews` | where step plans and reviews are written |
| `paths.rule_files` | the project's rule files, read in full by every role and every review |
| `suites` | one command that runs every test suite and prints counts and failures |
| `checker` | a command that exits non-zero when the change breaks a rule a script can decide |

## Use

```sh
claude --agent arch-builder-workflow:architect
```

Tell it what you want to build, or ask it to resume: it reads the status page and says where the
work stands. When a step closes, `/clear` is safe; the architect comes back from the status page.

## Conventions and the report gate

- **Conventions.** The `conventions` skill is preloaded into every role. It holds default code rules
  (expressions, function names and size, file size, folders, comments, Python typing). The
  project's own `CLAUDE.md` still reaches every role and wins where it differs.
- **Report gate.** A `PreToolUse` hook on `SubagentHandback` runs the project's `checker` when a
  role reports. While it fails, the report is sent back with the checker's output, up to five times
  per agent. It applies only to roles spawned in the background, which the architect does. The
  gate lowers how often the architect finds failures; the architect still runs the checker itself.

## Requirements and limits

- Claude Code with plugin agents, preloaded skills and the `SubagentHandback` tool. Tested on
  2.1.332.
- `python3` on the `PATH`, for the gate.
- The roles share one working tree, so groups build one at a time.
- Verified: skill preload into a role, `${CLAUDE_PLUGIN_ROOT}` in agent and skill text, the gate
  denying and then accepting a report, the architect's `model` frontmatter applying under `--agent`.
  Not verified: how a long role behaves across its own context compaction.

## Development

```sh
PYTHONDONTWRITEBYTECODE=1 python3 -m pytest -q -p no:cacheprovider tests
claude plugin validate .
```
