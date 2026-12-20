---
name: status
description: Where a codewright build or refactoring stands against its master plan - the current step out of the total, each group's stage and round, what is done, what is ahead, and what waits on the user. Read-only. Use when the user asks where things are, what's left, or what they need to do.
---

# Status

Answer "where are we against the master plan?" from the project's files, never from memory: a lead's
context is a summary of a summary, and the files are what the next session will read. Change
nothing, spawn nothing, and run no suite.

## Read

1. `.claude/codewright.json` at the repository root. Without it, say that codewright is not set up
   here, and stop.
2. The status page (`paths.status`): its current state, its open items and the last suite totals.
   It names which master plan is live; without a word on it, use `paths.master_plan`, or
   `paths.refactor_plan` when only that one exists.
3. That master plan: its steps, each with its number and title.
4. The newest step plan and the newest review in `paths.plans` and `paths.reviews`, by name, for
   the groups of the current step and the verdict of its last stage.
5. The backlog (`paths.backlog`), if there is one: only how many entries are open.
6. `git log --oneline -15` and `git status --short` in each repository the config lists under
   `repositories` (this one alone without it).

## Check

Compare the status page with git. A commit the page does not list, a commit the page names that git
does not have, or uncommitted work no live stage explains is a mismatch: report it as one, with both
sides, and never pick one of them as the truth.

## Answer

Briefly, in this order:

- **Now:** the step, as "step N of M", with what it builds in words; its profile.
- **The step's groups:** one line each, with its stage and round, or done with its commit.
- **Done:** the finished steps, one line in all unless the user asks for more.
- **Ahead:** one line per remaining step, in words.
- **Waiting on you:** each thing only the user can do (a decision, a manual check, a push, an
  outside dependency), with what it blocks. Say "nothing" when nothing is.
- **Backlog:** how many entries are open, in one line; list them only if the user asks.
- **Mismatches:** only if the check found any.

Give each decision ID or step number its meaning in words: the user does not remember them.
