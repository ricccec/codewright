---
name: pause
description: Bring a codewright lead to a safe stop, so the user can close Claude Code and restart it without losing work - start nothing new, let the running role hand back or stop it with `now`, and record on the status page exactly where to pick up. Use when the user wants to pause, close or restart the session.
argument-hint: "[now]"
---

# Pause

Argument: **$ARGUMENTS**. Empty means pause at the next safe point; `now` means stop the running
roles too. This is for the lead's session: in any other, say so and stop.

A role does not survive a closed session, but its report and its files do. The aim is the earliest
point where everything the next session needs is on disk.

## 1. Stop starting things

From here on, spawn no role, start no stage, review or suite run, and answer no `READY`. This holds
through every hand-back that arrives while you wait, until the user says to carry on.

Stop your own background jobs. A review you had not finished is dropped: the next session does it
again from the report. Remove its review copy (`git worktree remove --force <scratch>`), except one
that a commit still has to be checked against.

With streams open (`codewright-stream list`), all of this goes for each of them: open none, land none
and close none. A landing already running is the one exception: let it finish, even with `now`. An
interrupted rebase is as bad as a commit left halfway.

## 2. Let what is running land

- **Roles are working.** Tell the user at once which ones, on what, and that
  `/codewright:pause now` stops them instead. With several streams, wait for all of them. Then end your turn: a `READY`, `HOLD` or
  `NOTHING TO PREPARE` wakes you. Do not review what they hand back.
- **You approved a stage and have not committed it.** Commit it and check the commit as the
  `stage-loop` describes, even with `now`. It takes moments, and a commit left halfway is the worst
  state to leave. If the user has not agreed to your commits, leave it and record it.
- **Scouts or a merger are working.** Wait for all of them; with `now`, stop them. A finished
  report stays good, and only the missing ones run again.
- **Nothing is running.** Go to step 3.

With `now`, stop each other running role with `TaskStop`. Never discard, revert, stash or commit
what it left in the tree. Its files are unfinished, and may hold a bug it planted on purpose to
prove a test, so record them as such.

## 3. Record

Bring the status page up to date, and write a `Paused` section right after the guard, replacing any
earlier one. With streams open, give each its own block of the points below, with its worktree and
branch, and one next action per stream, in the order to do them:

- **When**, and which lead.
- **Where:** the milestone, its profile, the change, the stage and the round, each in words too.
- **State of the stage:** handed back and not reviewed, waiting for a commit, on hold with a
  question, stopped unfinished, or nothing in progress.
- **Paths:** the milestone plan, and the last report and review.
- **Uncommitted files**, from `git status --porcelain --untracked-files=all` in each repository and
  each stream's worktree, and which role left them. Say which were there before the stage.
- **Suite totals** after the last approved commit.
- **Next action:** the one thing the next session does first, precise enough to act on without this
  conversation: "review the build of change 3, round 2, from `<report>`".
- **Said but not written:** anything the user decided or asked in this conversation that no file
  holds yet. A decision goes in the register as usual.

Read the section back and check that each path in it exists.

## 4. Hand over

Check first whether this session runs in the background. Claude Code moves it there on `/bg`, or on
`←` at an empty prompt, and closing it then only detaches it:

```sh
claude agents --json | python3 -c 'import json, os, sys; print(*(s["kind"] for s in json.load(sys.stdin) if s["sessionId"] == os.environ["CLAUDE_CODE_SESSION_ID"]))'
```

Tell the user, in this order:

1. **Safe to close**, with the state in one sentence. With `now`, name the unfinished files. If the
   command printed `background`, say **safe to stop** instead: `/stop` ends the session, while `/exit`,
   Ctrl+C or closing the terminal leave it running, and `--continue` then refuses to open it. If the
   command failed, say that this holds in case they ever moved the session to the background.
2. How to restart: their usual launch command with `--agent codewright:<lead>` and
   `--resume <the value of CLAUDE_CODE_SESSION_ID>`, which opens this conversation. The plugin's folder
   is `${CLAUDE_PLUGIN_ROOT}`: unless that is inside a `plugins/cache` folder, the plugin is not
   installed, so the command also needs `--plugin-dir ${CLAUDE_PLUGIN_ROOT}`, on a resume too.
3. Anything waiting on them.

Then stop. If the user says to carry on in this same session, do what `lead-conduct` says under
"After a pause".
