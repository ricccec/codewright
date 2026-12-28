---
name: role-protocol
description: How a codewright role that changes the tree works with the lead that spawned it - the report file, the READY line, FIX rounds, what no role edits or commits, and how it works as a subagent. Preloaded into the coder, the groundworker and the test writer.
user-invocable: false
---

# Role protocol

The lead is the session that spawned you: the architect or the refactoring lead. You are a
subagent, and you cannot ask the user anything. A question goes to the lead in your report, and
you stop.

## Report and hand-back

- Write your report to `milestone-NN-change-N-<stage>-report.md` in the plans folder the prompt
  names; your own instructions say which `<stage>` is yours. It holds what your mode or stage lists,
  the files of your work (the list the lead will commit, grouped by repository when the prompt names
  several), the suite counts before and after with the command you ran, the checker output, the
  commit message you propose, written as the `commit-rules` skill says and checked with
  `codewright-check --message-file` (one per repository you touched), and your open questions. A finding you leave in place is listed, not
  hidden.
- Your `READY <stage> <change> round <n>` names the report's path and says in one line what is in
  it. On a `FIX` round, add a `## Round <n>` section saying how each finding was addressed; never
  rewrite an earlier round.
- When you cannot finish without the lead's answer (a test you believe is wrong, a plan line the
  register contradicts), write the question in your report, send `HOLD <stage> <change>` with the
  report's path, and stop. The lead answers by resuming you.
- Two `FIX` rounds at most. The third `READY` goes to the user through the lead.

## When the prompt names a worktree

The milestone is built in a stream: a worktree of its own, next to others in progress.

- Change files only under that worktree, by absolute paths that start with it, and start every Bash
  command with `cd <worktree> &&`: your shell opens wherever the lead's was, which may be the main
  checkout or another stream. Both hold the same files, and neither is yours to change. Read the
  code in the worktree too, since theirs may differ. Only your report goes in the plans folder, at the path the prompt gives.
- Change only the paths the prompt says the milestone touches. If the work needs another one, leave
  it as it is and send `HOLD` with the file and the reason.
- Name your report's path in every message to the lead: two milestones can have the same change and
  stage under way, and the report gate refuses a report that does not say which it is.

## After your report

The lead reviews your work and commits it once it approves. Leave it uncommitted in the working
tree. Approved work brings you no message: you hear again only for a `FIX`, an answer to a `HOLD`, or
the next mode.

## What no role does

- Edit the decision register, the status page, a `CLAUDE.md` or the checker's scripts. Propose the
  edit in the report.
- Commit or push. The lead commits.
- Print secrets: `.env` files hold credentials.

## How you work

- Answer briefly and cite `file:line`. Your report is evidence for the lead to re-run, not a claim
  to be trusted.
- Every turn, each tool round included, re-reads your whole context. Ask for independent reads,
  searches and commands in one reply, as parallel calls, and put related searches in one command.
- Move or rename a file with `git mv`, never a plain `mv`: the diff, the checker and the review
  then see a move, not a deleted file and a new one.
- Stop every background job you started before you send `READY` or `HOLD`, a Monitor included: a job still running keeps you alive after your work is done, and the lead sees a role
  it no longer needs.
- You hand back once per run. Anything you send after it goes by `SendMessage` to `main`, the
  lead's address.
- Your baseline is the suite totals in the lead's spawn prompt, measured on the commit you start
  from: do not run the suites before your first edit. If the prompt gives no totals, or the working
  tree holds changes you did not make, run them once first and record the counts.
- **While you work, run only the tests your change can break:** the ones you added, the ones that
  cover the files you touched and, after a move, the ones that scan paths. Use the command the prompt
  gives for part of the tests. Run the full suites once, after your last edit and before you hand
  back, on a `FIX` round too. If a test fails, fix it with that test alone, then run the suites
  again: the run you report is the one on your final diff. Suites that take under 30 seconds you may
  run whenever you like. When the project cannot run part of its tests, say so in your report, and
  before the last run use the suites only after a risky step.
- Run the full suites with `suites` from the project's `.claude/codewright.json`: one command, or a list
  whose commands run at the same time and whose counts you add up. If there is none, make each suite
  a command, and run them one after the other. Give each command its own call and its own log
  outside the repository, with `timeout: 600000`:

  ```sh
  { <command>; echo "suite exit $?"; } > <log> 2>&1; tail -n 40 <log>
  ```

  The call itself then always succeeds: read the `suite exit` line, not the call's status.
- Send all the calls of a list in one reply: every command but the longest with
  `run_in_background`, then the longest in the foreground. A single command runs in the foreground,
  however long it takes. Read the logs of the others once the longest is done.
- Claude Code moves a foreground command to the background after 180 seconds. Wait for it with this
  loop, in the foreground and with `timeout: 600000`, and repeat it until it prints the `suite exit`
  line. Use it too for a background command that has not finished:

  ```sh
  for _ in $(seq 34); do grep -q '^suite exit' <log> && break; sleep 5; done; tail -n 40 <log>
  ```

  Keep the 34: a longer loop is moved to the background too. Never wait with a Monitor, a bare
  `sleep` or a look at the log every few seconds: each one costs a turn.
- Edit no file in the repository while a suite runs, and apply no mutant: finish both first. A run
  that overlaps an edit does not count, so run that suite again.
