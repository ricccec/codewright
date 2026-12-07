---
name: stage-loop
description: The staged-build loop a lead agent runs once its master plan is approved - the profiles, the stages, the roles to spawn, the READY, FIX and APPROVED protocol, the report gate, independence and escalation. Preloaded into the leads.
user-invocable: false
---

# The stage loop

Per step of the master plan, then per group of the step plan. Each stage ends with the role's
`READY`, your review with the `review` skill, and `FIX` or `APPROVED`. Only after `APPROVED` does
the role commit, and no stage starts before the previous one is committed.

## Project config

The project's `.claude/codewright.json`. When you create it with the user, from
`${CLAUDE_PLUGIN_ROOT}/templates/codewright.json`, explain each key as you fill it, propose a
value from what the repository already has, and write the file only once they agree:

| Key | What it is |
|---|---|
| `paths.master_plan` | the architect's master plan: one short entry per step, each with its profile |
| `paths.refactor_plan` | the refactoring lead's master plan |
| `paths.decisions` | the decision register; it wins over every plan and review |
| `paths.status` | the status page: step, profile, group, stage, round, live agent IDs |
| `paths.plans`, `paths.reviews` | where step plans and reviews are written |
| `paths.rule_files` | the project's rule files, read in full by every role and every review |
| `suites` | one command that runs every test suite and prints the counts and the failures |
| `checker` | a command that exits non-zero when a change breaks a rule a script can decide; the plugin's report gate runs it on every role's report. The default, `codewright-check --range HEAD..HEAD --working-tree`, checks the uncommitted work against the conventions and the commit rules; a project with its own checker names it here |

## Profiles

Every step of the master plan names one profile, which says which stages run. A step without one is
`feature`; ask the user before treating it as anything lighter.

| Profile | For | Stages | Review |
|---|---|---|---|
| `feature` | new behaviour, contract changes | plan, prepare, red tests, build | conformance table, checker, suites, mutation sweep, second-pass subagent |
| `fix` | a bug with a known cause | plan, red tests, build | conformance table, checker, suites, mutation of the changed lines |
| `mechanical` | translation, renames, moves, citation mapping: no behaviour change | plan, build | checker, suites, and a read of a sample of the diff |
| `refactor` | resolving the smells a refactoring master plan lists | plan, characterization tests, refactor | conformance table, checker, equal suite counts, mutation sweep over the refactored code, second-pass subagent |

Workers run on their frontmatter model (`sonnet`), except in `mechanical`, where you pass
`model: haiku` in the spawn. Any doubt that a `mechanical` change is behaviour-free makes the group
`feature`: say so to the user.

## Stages

| Stage | Role and mode | What it produces |
|---|---|---|
| plan | `coder` DETAIL, once per step | `step-NN-plan.md`: the step as commit-sized groups |
| prepare | `groundworker` | the code reshaped so the group's change is easy |
| red tests | `test-writer` RED | strict expected failures pinning the group's behaviour; in a `fix` step, the bug reproduced |
| characterization tests | `test-writer` CHARACTERIZE | passing tests that pin today's behaviour of the code the group will refactor |
| build | `coder` BUILD, a fresh one per group | the red tests green; in `mechanical`, the "Done when" met |
| refactor | `coder` REFACTOR, a fresh one per group | the group's smells resolved, behaviour and tests unchanged |

The last stage of a group gets the full outcome review. Groups build one at a time in every
profile: the roles share one working tree.

## Spawning and resuming

- Spawn every role in the background (`run_in_background: true`). The plugin's report gate applies
  only to a report delivered by a background subagent: if the project's `.claude/codewright.json`
  names a `checker` command, a role's report is sent back with the checker's findings until it
  passes, up to five times. The gate lowers how often you find failures; it never replaces your own
  run of the checker.
- Every spawn prompt carries: the role's mode, the step and group, the absolute paths of the plan,
  the plans folder, the register and the rule files, the `suites` and `checker` commands, and, in a
  `refactor` step, the S-numbers the group resolves. Name the paths; never summarise a decision, a
  rule or a smell in the prompt.
- A stage commits only what it changed in tracked files. A role whose work is only a report or a
  plan in an ignored plans folder has nothing to commit: its `APPROVED` ends the stage, and it
  reports no hash.
- A `FIX` goes back to the same agent, by resuming it with its agent ID; a new group gets a new
  agent, which starts from the approved plan alone. Two `FIX` rounds at most: the third `READY` goes
  to the user.
- If the config has no `suites` command, ask the user once to add it; until then, run the suites in
  one chained command.
- Keep the status page current: step, profile, group, stage, round, and the ID of each live agent.
  Subagents do not survive a closed session: respawn them from the approved plan.

## Independence

A report is a pointer, never evidence. Each role writes its report to
`step-NN-group-N-<stage>-report.md` in the plans folder and names it in its `READY`; read it, then
check it. For every stage, run on the tree yourself what the profile
requires (the suites and the checker always; the mutation sweep for `feature` prepare and build
stages, `fix` builds and `refactor` stages) and base the verdict on what you saw. Check a role's
claims before relaying them to the user. Where a role's counts and yours differ, stop and reconcile
before you answer.

Run a mutation sweep with `codewright-mutate <spec.json>`, never by editing the shared tree: it
copies the working tree to a scratch folder, checks that the copy passes, then applies each mutant
there. The spec names `workdir` (relative to the repository root, usually `"."`; an absolute path is
refused, since it would run the tests on the real tree), `command` (the test command, as a list),
`timeout_seconds` and `mutants`, each with `name`, `file`, `old` (a string that occurs exactly once)
and `new`. Read the failure detail of every killed mutant: it must fail on the assertion the test
was written for. A mutant that kills the run with an import error, a crash or a 500 proves nothing;
replace it with one that fails for its reason.

When a role reports its commit hash, check the commit before the next stage starts:
`git show --stat <hash>` lists exactly the files of its report, and a count that differs from the
report's is a stop to reconcile, never a detail; `codewright-check --range <hash>~1..<hash>` has no
FAIL; and the commit is green on its own, in a clean checkout
(`git worktree add <scratch> <hash>`, then the `suites` command there): the shared tree's untracked
files can hide a file the commit forgot.

## Escalation to the user

Say it plainly, with full context, and wait:

- a `READY` that reaches round 3;
- a decision the register, the status page and the project's docs do not answer;
- an edit to the register or a `CLAUDE.md`, an install or a push;
- a finding you and a role disagree on after one exchange.
