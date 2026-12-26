---
name: streams
description: How a codewright lead runs two or more independent milestones side by side, each in a stream with its own worktree and branch - which milestones may run together, opening, spawning, reviewing and landing. Invoke when the project's config sets max_streams, before you write or revise a master plan and before you start a milestone.
user-invocable: false
---

# Streams

A stream is a git worktree and a branch on which one milestone runs the `stage-loop`, one change at
a time as always. Two streams are two milestones in progress at once, under one lead.
`codewright-stream` creates, checks and lands them.

They are on only when the config sets `max_streams` to 2 or more, the most that may be open at once.
Without it, run the milestones one after the other in the main checkout.

## Planning for them

Each milestone of the master plan carries two more lines, which the user approves with the rest:

- **Needs:** the milestones that must have landed before it starts, or "nothing".
- **Touches:** the folders and files it may change, tests included, relative to the repository root.
  When it renames something or changes a signature, that includes every file that calls it.

Look for the cut that makes milestones independent, and never force one:

- Separate subprojects or packages are the natural streams. Modules of one application qualify too,
  when their milestones share no file: check the routes, the models and the configuration first.
- When several layers build one feature, such as a frontend and the services behind it, plan one
  milestone that fixes their contract, then one per layer that needs only that, then one that joins
  them and tests the whole.
- A file that many milestones edit makes them dependent. Settle it before you call them so:
  - **It can be split** (a size allowlist, a registry of routes): propose a small milestone first
    that gives each subproject or source folder its own file, all read by the same code.
  - **It lists the source files, and neither the suites nor the checker reads it** (an IDE project
    beside a Makefile): leave it out of every `Touches`, and tell each role to put the entries it
    would add, change or remove in its report. Once no stream is open, a `coder` adds them all in one
    commit, checked against the files on disk. Note the debt on the status page, and tell the user
    that this build is behind until then: nothing is pushed or released before that commit.
  - **Anything else** keeps them dependent.
- When only a small change to shared code keeps two milestones apart, such as a rename or a new
  signature, move it with its callers into a small milestone that lands before the streams open.

## Which milestones may run together

All of these hold, for every pair:

- neither needs the other, directly or through a third, and all that each needs has landed;
- their `Touches` do not overlap, and neither includes a lockfile, a migration sequence or a
  generated file that the other's work would change too;
- neither changes an interface, a schema or a shared module the other uses. Judge by what the other's
  code calls or reads, not by what it includes or imports: a changed name, signature or behaviour it
  relies on counts, a private or purely added declaration does not;
- no open question or pending decision of one could change the other.

The tool checks only the paths. The rest is your judgement, made on the code and not on the plan's
titles. In doubt, run them one after the other, and say why in a line.

## Opening

1. Have the milestone's plan written first: spawn its `coder` in Mode DETAIL while another milestone
   runs. It reads the main checkout and changes no code.
2. Review the plan. Then check the pair again, now on the files the plan names. If it goes beyond
   `Touches`, correct the master plan and check once more.
3. Open it: `codewright-stream open <milestone> --touches <path>...`. It starts from the last commit
   of the branch the main checkout is on.

Never mix the two ways of working. While any stream is open, no role changes the main checkout; a
milestone in progress there finishes before the first stream opens. A milestone with nothing to run
beside it needs no stream.

## Working in them

- **Spawn prompts** name the stream's worktree by its absolute path as the only place to change
  code, and the paths it touches. The plans folder, the register, the status page and the rule files
  outside the repository keep their paths in the main checkout. Give the suite totals of that stream.
- **Your own commands** on a stage, `codewright-review-copy`, `codewright-mutate`,
  `codewright-check` and the commit, run from the stream's worktree: start each with
  `cd <worktree> &&`, the ones after a spawn or a review of the other stream above all. A role's
  shell opens where yours is, so run a `cd` to its stream's worktree before you spawn it. The register, the status page and the reviews stay in the main checkout.
- **Keep both streams moving.** When several things wait, first do what puts a role back to work:
  send a `FIX`, answer a `HOLD`, spawn the next stage of approved work. Then review, one stage at a
  time, the one that has waited longest first. Never mix two stages in one review.
- **Read which milestone a message is about** from its report's path: two streams can both send a
  `READY build 2 round 1`.
- **A question for the user stops only its own stream.** Ask it, naming the milestone in words, and
  carry on with the other unless the answer could change it too.
- **A decision taken meanwhile** may bind both streams. Name it in the next prompt of each stream it
  binds; if a committed change now goes against it, amend that milestone's plan.
- **A role that needs a file outside `Touches`** sends `HOLD`. If the file is safe for this stream
  alone, run `codewright-stream extend <milestone> --touches <path>`, correct the master plan and
  resume the role. If the other stream needs it too, the milestones are dependent: let one land
  first, and hold the other until then.

## Landing

When the last change of a milestone is approved and committed, land it before you start anything new
in its place:

1. `codewright-stream land <milestone>`, with `timeout: 600000`. It rebases the stream on its target
   branch, runs the suites and the checker there if the target had moved, and fast-forwards the
   target only when they pass. It never pushes. The rebase gives the commits new hashes.
2. `codewright-stream close <milestone>`.
3. Report the milestone done, run the smoke gate if it is due, and look for the next milestone that
   may run beside what is open.

The user's yes to your commits must cover this too. When streams are on, ask this in place of the
`stage-loop`'s question, once per session and before the first commit: "I commit each stage I approve,
on the milestone's own branch when it has a stream, and land finished milestones on `<branch>`,
without pushing; still fine?". If the user turned streams on in this session, that yes already
covers it: ask nothing.

A landing that does not succeed means the milestones were less independent than you judged. Land no
other stream until it is settled, and say so to the user:

- **A run failed.** Nothing landed, and the stream now sits on top of the target, so the failure can
  be reproduced there. Read the log, then send the milestone's last role a `FIX` with it, or spawn a
  new `coder` if that one is gone. Review and commit the fix in the stream, and land again: the runs
  repeat until they pass.
- **A conflict.** The rebase was undone. Show the user the files and both sides' intent. Recommend
  that a `coder` resolves the rebase in the stream, that you review each resolved file, and that you
  then land. Never resolve it yourself.
- **Refused.** Read the reason. Uncommitted files or files outside `Touches` are work you have not
  accounted for. Never use `--discard` without the user's yes: it drops commits.

## Recording

The status page has one block per open stream: its milestone and profile, the worktree, the branch,
what it touches, the change, the stage, the round, the live agent and the stream's own suite totals.
After a landing, the project's totals are those of the landing's run, or the stream's own if nothing
ran again.
