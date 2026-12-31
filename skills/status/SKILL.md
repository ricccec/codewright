---
name: status
description: Where a codewright build or refactoring stands against its master plan - the current milestone out of the total, each change's stage and round, what is done, what is ahead, and what waits on the user. Read-only. Use when the user asks where things are, what's left, or what they need to do.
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
3. That master plan: its milestones, each with its number and title.
4. The newest milestone plan and the newest review in `paths.plans` and `paths.reviews`, by name,
   for the changes of the current milestone and the verdict of its last stage. Older projects name
   them `step-NN-…`, and their plans say step for milestone and group for change.
5. The backlog (`paths.backlog`), if there is one: only how many entries are open.
6. `git log --oneline -15` and `git status --short` in each repository the config lists under
   `repositories` (this one alone without it).
7. `codewright-stream list` when the config sets `max_streams`, and the two git commands of point 6
   in each open stream's worktree.

## Check

Compare the status page with git, each open stream's block with its own worktree. A stream only one of
the two knows, a commit the page does not list, a commit the page names that git
does not have, or uncommitted work that no live stage or `Paused` section explains is a mismatch:
report it as one, with both sides, and never pick one of them as the truth.

## Answer

Use this layout, so the user finds each thing in the same place every time. An example:

```markdown
**Milestone 4 of 9: import contacts from a CSV file** · 🔴 waiting on you

**Waiting on you**
1. Should duplicate contacts be merged or skipped? Blocks change 3.

| change | state | stage |
|---|---|---|
| 1. Read the file | 🟢 done | `a1b2c3d` |
| 2. Validate the rows | 🟡 in progress | tests, round 2 |
| 3. Save the contacts | 🔴 blocked | waits on question 1 |
| 4. Show the errors | ⚪ not started | |

**Next:** review the tests of change 2.

**Ahead:** 5. export · 6. search · 7. sharing · 8. permissions · 9. mobile layout

3 milestones done · 2 backlog ideas
```

- **Headline:** the milestone out of the total, what it builds in words, and one state: `🔴 waiting on
  you` when anything does, `⏸ paused`, or `🟡 working`. When it is paused and something also waits on
  the user, give both. Between milestones, the headline is the next one, `⚪ not started`; with none
  left, say that the plan is done.
- **Mismatches:** right under the headline, one line each, starting with `⚠️ Mismatch:` and giving
  both sides. They make the rest less certain, so the user reads them first.
- **Waiting on you:** each thing only the user can do (a decision, a manual check, a push, an outside
  dependency), with what it blocks. Numbered, so the user can answer by number.
- **Changes:** one row per change of the milestone, with these four markers only, each with its word.
  `stage` is the stage and its round, the commit of a finished change, or what blocks it. Keep cells
  to a few words: wide tables wrap badly in a terminal.
- **Next:** the next action, one line.
- **Ahead:** the remaining milestones, a few words each.
- **Last line:** how many milestones are done and how many backlog entries are open. List either only
  if the user asks.

With streams open, write one **Waiting on you** list on top, for all of them, then for each stream its
headline, its mismatches, its table and its next action.

Leave out any part with nothing to say, its title included, and add no other part. Give each
decision ID or milestone number its meaning in words: the user does not remember them.
