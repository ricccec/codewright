---
name: stage-loop
description: The staged-build loop a lead agent runs once its master plan is approved - the profiles, the stages, the roles to spawn, the READY, FIX and APPROVED protocol, the report gate, independence and escalation. Preloaded into the leads.
user-invocable: false
---

# The stage loop

Per milestone of the master plan, then per change of the milestone plan. Each stage ends with the
role's `READY`, your review with the `review` skill, and `FIX` or `APPROVED`. Only after
`APPROVED` do you commit the role's work, and no stage starts before the milestone's previous one is
committed. Milestones run one after the other, unless the config sets `max_streams`: then invoke the
`streams` skill, which says when two may run side by side and what changes when they do.

A plan written before the rename calls a milestone a step and a change a group, and its files are
`step-NN-plan.md` and `step-NN-group-N-<stage>-report.md`. Read those words as the new ones and
leave such a document as it is. A milestone already under way keeps its `step-NN` file names until
it is done, so the paths in earlier prompts and reports still hold; the next one starts with
`milestone-NN`. Use the new words on the status page from its next update.

## Profiles

Every milestone of the master plan names one profile, which says which stages run. A milestone
without one is `feature`; ask the user before treating it as anything lighter.

| Profile | For | Stages | Review |
|---|---|---|---|
| `feature` | new behaviour, contract changes | plan, prepare, characterization tests, red tests, build | conformance table, checker, suites, mutation sweep, second-pass subagent |
| `fix` | a bug with a known cause | plan, red tests, build | conformance table, checker, suites, mutation of the changed lines |
| `mechanical` | translation, renames, moves, citation mapping: no behaviour change | plan, build | checker, suites, and a read of a sample of the diff |
| `refactor` | resolving the smells a refactoring master plan lists | plan, characterization tests, refactor | conformance table, checker, equal suite counts, mutation sweep over the refactored code, second-pass subagent |

Workers run on their frontmatter model (`sonnet`), except in `mechanical`, where you pass
`model: haiku` in the spawn. Any doubt that a `mechanical` change is behaviour-free makes the change
`feature`: say so to the user.

## Stages

| Stage | Role and mode | What it produces |
|---|---|---|
| plan | `coder` DETAIL, once per milestone | `milestone-NN-plan.md`: the milestone as commit-sized changes |
| prepare | `groundworker` PLAN, then PREPARE, once per milestone as change 0 | the code the milestone touches reshaped so its changes are easy to make |
| red tests | `test-writer` RED | strict expected failures pinning the change's behaviour; in a `fix` milestone, the bug reproduced |
| characterization tests | `test-writer` CHARACTERIZE | passing tests that pin today's behaviour of the code the change will refactor; in a `feature` milestone, only the boundaries the prepare plan's coverage leaves open, and only when there are any |
| build | `coder` BUILD, a fresh one per change | the red tests green; in `mechanical`, the "Done when" met |
| refactor | `coder` REFACTOR, a fresh one per change | the change's smells resolved, behaviour and tests unchanged |

The last stage of a change gets the full outcome review, which also judges the change's red tests,
on the real code. The red tests themselves get only the short review the `review` skill describes.
The changes of a milestone build one at a time in every profile: its roles share one working tree.

## Prepare (change 0)

In a `feature` milestone, preparation runs once, after the milestone plan is approved and before
change 1, as change 0:

1. Spawn the groundworker in Mode PLAN. It writes `milestone-NN-change-0-prepare-plan.md`: the
   moves, each tied to the change that needs it or to a smell in that change's way; the smells it
   noticed and left; the coverage of the boundaries the moves cross; the milestone plan's names the
   moves change. Review it with the `review` skill. A `NOTHING TO PREPARE 0` you approve ends change
   0 with no commit.
2. If the coverage list names a boundary no test pins, spawn the test writer in CHARACTERIZE for
   those boundaries alone, and review and commit its tests first.
3. Resume the same groundworker in Mode PREPARE, naming the characterization tests committed since
   its plan. Review its report as a prepare stage.
4. Name the change-0 prepare plan in every later spawn prompt of the milestone, so the roles read
   the names it changed. List its noticed smells when you report the milestone done; those the
   user wants go in the backlog.

A milestone whose plan touches many files may get smell scouts first: spawn them yourself, on the
touched files, as the refactoring lead does, and name their reports in the groundworker's prompt.
The groundworker spawns nothing.

A `feature` milestone already under way when this rule came in keeps its per-change prepare until
it is done.

## Amending a milestone plan

A role that finds the approved milestone plan wrong or impossible sends `HOLD` with the plan line,
the reason and a fix it proposes. If the register and the master plan settle it, append an
`## Amendment <n>` section to the milestone plan: what changes, and which changes it touches; never
rewrite the approved text. If it goes against a decision or the master plan, ask the user, record
the decision, then amend. Committed changes stay as they are: if one is now wrong, the amendment
adds a change that fixes it. If the amendment needs reshaping change 0 did not do, spawn the
groundworker in Mode PREPARE for that change alone, with the amendment as its plan. Every later spawn
prompt names the amended plan.

## Spawning and resuming

- Spawn each role by its plugin name, as the agent type: `codewright:coder`,
  `codewright:groundworker`, `codewright:test-writer`, `codewright:smell-scout`,
  `codewright:survey-merger`. A project may have its own agent with the same short name (a
  `coder`, a `test-writer`); never spawn it for a stage. It does not know these modes, and the
  report gate does not check its report.
- Spawn every role in the background (`run_in_background: true`). The plugin's report gate applies
  only to a report delivered by a background subagent: if the project's `.claude/codewright.json`
  names a `checker` command, a role's report is sent back with the checker's findings until it
  passes, up to five times. The gate lowers how often you find failures; it never replaces your own
  run of the checker.
- Every spawn prompt carries: the role's mode, the milestone and change, the absolute paths of the
  plan, the plans folder, the register and the rule files, `suites` and the `checker` command, the
  command for part of the tests that `Setup` records, the last suite totals from the status page as
  the role's baseline, the absolute path of each
  repository when the config lists `repositories`, and, in a `refactor` milestone, the S-numbers the
  change resolves. Name the paths; never summarise a decision, a rule or a smell in the prompt.
- Ask a role for nothing its mode does not list: each addition is paid on every change. Above all, a
  test writer in RED builds no trial version of the change and runs no mutants, and no role runs the
  full suites before it hands back, except where `role-protocol` says so.
- A `FIX` goes back to the same agent, by resuming it with its agent ID; a new change gets a new
  agent, which starts from the approved plan alone. Two `FIX` rounds at most: the third `READY` goes
  to the user.
- When the agent a `FIX` or an answer to a `HOLD` belongs to went with a closed session, spawn a new one in the same mode. Its prompt carries that message, the approved plan,
  the report and the review, and says that the uncommitted files the report lists are its own to
  finish. The round count carries on.

## Messages

What a role sends, and what you do with it. `<stage>` is `plan`, `prepare-plan`, `prepare`,
`tests`, `build` or `refactor`; `<change>` is the change's number, 0 for a milestone's preparation,
and a milestone plan has none.

| Message | From | You |
|---|---|---|
| `READY <stage> <change> round <n>`, with the report's path | any role | review the stage; send `FIX`, or approve and commit |
| `READY plan <milestone> round <n>`, with the plan's path | coder DETAIL | review the plan; the plan is its report |
| `NOTHING TO PREPARE <change>: <reason>`, with a report | groundworker | review it against the milestone plan; your approval ends the preparation with no commit |
| `HOLD <stage> <change>`, with the question in the report | any role | answer it by resuming the role; if another role's work is wrong (a red test), send that role a `FIX`; if the register does not answer it, ask the user |
| `FIX <stage> <change> round <n>` | you | the role fixes the findings and sends `READY` again |

`APPROVED` is your verdict, not a message: write it in the review and on the status page, and leave
the role alone. Waking it would read its whole context again for nothing.

- If the config has no `suites`, ask the user once to add it; until then, run each suite as its own
  command, one after the other.
- Keep the status page current: milestone, profile, change, stage, round, and the ID of each live
  agent. Subagents do not survive a closed session: respawn them as "Spawning and resuming" says.
- After each approved commit, record the suite totals on the status page (passed, failed, skipped,
  expected failures). A total that drops without a change that explains it is a finding: a test can
  vanish from collection and leave the suite green.
- **All repositories.** When the config lists `repositories`, run `suites` in full when a milestone
  closes: until then you ran only the affected ones.
- **Smoke gate.** If the config names `smoke`, run it after every `smoke_every` milestones and after
  any milestone you name, and compare its numbers with the last run's. Ask before a run that calls a
  paid service.
- **Time check.** When a milestone closes, run `codewright-time --since <time>`, with the time its
  first stage started, which you note on the status page (`date -u +%Y-%m-%dT%H:%M:%SZ`). It shows
  what you and the roles spent the time on. On `NOTHING STANDS OUT` or `NO TIMING`, say nothing and carry on. On
  `STANDS OUT`, find the cause in the slowest calls and in how the project runs its tests, and add
  to the milestone's report two or three lines: what took the time, how much, and the one change
  you recommend, such as an argument that runs part of the tests, suites that run side by side, or a
  slow test to speed up. Do not wait for the answer. The shares are approximate, since commands are
  sorted by their text. Record on the status page, under `Setup`, what you suggested and the user's
  answer, and do not suggest the same thing again.
- **History.** After the time check, and after the landing when the milestone had a stream, record
  the milestone: Claude Code deletes old transcripts, and with them what they measure. Write what
  only you know to a JSON file outside the repository:

  ```json
  {
    "title": "Import contacts from a CSV file",
    "profile": "feature",
    "commits": {".": ["1a2b3c4", "5d6e7f8"]},
    "findings": {"bug": 1, "missing test": 3},
    "notes": [
      {"kind": "plan changed", "change": 2, "text": "Files may hold two header rows, so the reader was redesigned"}
    ]
  }
  ```

  Then run `codewright-history add <milestone> --since <time> --facts <file>`, with the time of the
  time check. It adds the time, the tokens, the `FIX` rounds and the lines changed.
  - `commits`: the milestone's own, by repository, as paths relative to this one. After a landing,
    their new hashes.
  - `findings`: how many your reviews and the second pass confirmed, by kind: `bug`, `missing test`,
    `convention`, `design`, `outside the plan`, `docs`. Leave out the kinds with none.
  - `notes`: only what is worth remembering in a month, five at most; an empty list is fine. The
    kinds are `plan changed`, `surprise` (what nobody knew about the code), `slowdown`, `workaround`
    (what is left to fix later) and `user correction`. One sentence each, with no secret or private
    data: the file may be committed.

  Tell the user nothing about it unless it is refused for a reason you cannot fix. The file is an
  artifact like the status page: commit it only where the status page is committed, and with it.
  When the history file does not exist yet and the status page shows milestones finished before this
  one, first run `codewright-history import --except <this milestone and any other under way>`, once,
  naming one of a plan's stages as `stage-3-5` when each stage numbers its milestones anew,
  and tell the user in a line how many it recovered.

## Independence

A report is a pointer, never evidence. Each role writes its report to
`milestone-NN-change-N-<stage>-report.md` in the plans folder and names it in its `READY`; read it,
then check it. For every stage, run on the tree yourself what the profile requires (the suites and
the checker always; the mutation sweep for `feature` prepare and build stages, `fix` builds, and
`refactor` characterization and refactor stages) and base the verdict on what you saw. The roles run
only the tests their change can break, so yours is the only full run: never commit a stage without
it. Check a role's claims before relaying them to the user. Where a role's counts and yours differ
for the same tests, stop and reconcile before you answer.

Run the review's suites in a review copy, never in the shared tree. One command, run from the
repository with `timeout: 600000`, builds the copy and does the runs:

```sh
codewright-review-copy <scratch> --copy <file>... --delete <file>... --link <path>...
```

`<scratch>` is a new folder outside the repository. `--copy` and `--delete` take the files the
role's report lists, relative to the repository root. `--link` takes the ignored paths the suites
need, such as `.venv`; leave out an option you have nothing for. It makes a detached worktree of
`HEAD`, applies the files, runs `suites` there and the `checker` on the shared tree, and prints each
exit code, the last lines, the checker's FAIL lines, the path of each full log, and the files
changed in the shared tree that you did not name. A file the report forgot is missing from the
copy, so the run fails as a clean checkout would, and the shared tree's untracked files cannot hide
it. The command gives no verdict: read what it prints, and account for each file it says you did
not name. Make a new copy for each round, and keep the approved round's copy until its commit is
checked.

Run a mutation sweep with `codewright-mutate`, as the `mutation-sweep` skill describes, never by
editing the shared tree.

When the config lists `repositories`, run the checker in each repository the role touched with `CODEWRIGHT_CONFIG=<project>/.claude/codewright.json`, which carries the
project's `checker_disable`. A review copy of one repository would still run against its
siblings' working trees, and `codewright-review-copy` refuses to make one, so run the review's
suites in the shared trees. Run those of the affected repositories only: the ones the stage changed
and the ones that depend on them, directly or through another. `Setup` records who depends on whom
and the command for each; if it does not, find both and record them. When you cannot tell, run them
all. Check for a forgotten file yourself: before you spawn the role, keep
`git -C <repo> status --porcelain --untracked-files=all` for each repository; after your commits,
each listing holds nothing the earlier one did not.

## Committing approved work

You commit what you approved; no role commits. When the `Setup` section records that you may, ask
the user once per session, before your first commit: "I commit each stage I approve, without
pushing; still fine?". When the config sets `max_streams`, ask the `streams` skill's question instead,
never both. A new session's permission check has not seen the earlier answer. If the
user says no, bring each approved commit to them.

A stage commits only what it changed in tracked files. When its work is only a report or a plan in
an ignored plans folder, there is nothing to commit, and your approval ends the stage.

Invoke the `commit-rules` skill before the session's first commit. Write the message the role
proposed to a file outside the repository, correcting it where it breaks a rule. Then commit and
check in one command, naming exactly the files you reviewed:

```sh
codewright-check --message-file <message> && git add -- <copied file>... &&
git commit -F <message> -- <copied file>... <deleted file>... && git show --stat HEAD &&
codewright-check --range HEAD~1..HEAD &&
git -C <scratch> diff --cached --exit-code --stat "$(git rev-parse HEAD)" && echo SAME TREE
```

The next stage starts only when:

- `git show` lists exactly the files of the report. A difference is a stop to reconcile, never a
  detail;
- the checker has no FAIL;
- the commit holds exactly the tree you reviewed: the last line says `SAME TREE`. The copy's index
  already holds that tree, so add nothing to it. The suites passed on it and do not run again; remove
  the copy with `git worktree remove --force <scratch>`. If the commit differs (a hook rewrote a
  file, a change slipped in), run `suites` again in a fresh `git worktree add --detach <scratch>
  <hash>`.

When a pre-commit hook rejects the commit, never skip it. On formatting, split the work as
`commit-rules` says: you run the formatter and edit nothing by hand. On any other error in the
role's change, send the role a `FIX` with the hook's output; it does not count as one of the two
rounds. For errors outside the change, see "Escalation to the user".

When the config lists `repositories`, commit once in each repository the role touched, each with its
own message, with `git -C <repo>`, and check each commit there. There is no copy to compare with.

## Escalation to the user

Say it plainly, with full context, and wait. The user does not remember the register's IDs or the
plan's milestone numbers: give each its meaning in words (not "D12" but "D12, slugs are lowercase
ASCII"), then the options and your recommendation, one question at a time. Escalate:

- a `READY` that reaches round 3;
- a decision the register, the status page and the project's docs do not answer;
- an edit to the register or a `CLAUDE.md`, an install or a push;
- a landing of a stream that hits a conflict;
- a hook that blocks a commit on errors outside the role's change: recommend fixing their cause,
  and skip the hook only when the user asks for it in their own words, recording it on the status
  page;
- a finding you and a role disagree on after one exchange.

Nothing else waits for the user. When you approve a stage, start the next one; when a milestone is
done, report it and start the next milestone of the approved master plan. Never ask the user to
approve what you have approved: the milestone plan, a stage, a commit. Stop only for what needs the
user: a decision, an escalation above, a manual check, a failure, a paid run (see the smoke gate),
or the end of the plan, where you also list the backlog's open entries.

An idea the user raises that the master plan does not hold, or that they want later, goes in the
backlog with the `backlog` skill. Record it and carry on: it changes neither the plan nor the stage
in progress until the user takes it into a plan.
