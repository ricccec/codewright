---
name: commit-rules
description: How a codewright commit is written and made - the subject shape, the body, the scope, no plan wording, and the checks before committing. Preloaded into every role that proposes a commit message; the lead, which makes the commit, invokes it.
user-invocable: false
---

# Commit rules

These are the defaults. The project's own `CLAUDE.md` adds to them and wins where it differs,
unless a decision in the register settles that conflict otherwise. A rule the project overrides is
listed in the config's `checker_disable`, and the checker skips it.
`codewright-check --message-file <file>` checks a message before you commit; it decides the shape,
the length, the mood, the body, the plan wording and the register's decision IDs, not whether the
body is good.

## The message

- **The subject is `type(scope): description`.** For example
  `fix(installer): expand a typed ~ in the repo path`. The type is one of:

  | type | for |
  |---|---|
  | `feat` | a new capability |
  | `fix` | a bug fixed |
  | `refactor` | a change in structure that keeps behaviour |
  | `perf` | a change in speed or memory that keeps behaviour |
  | `test` | tests added or changed, and nothing else |
  | `docs` | documentation only |
  | `style` | formatting only |
  | `build` | packaging, dependencies, the build itself |
  | `ci` | the CI configuration |
  | `chore` | upkeep that fits none of the above |
  | `revert` | undoing an earlier commit |

  When a commit mixes kinds, the type names the one that matters most and the body mentions the
  rest. The scope may be left out only when no single module fits: `docs: …`.
- **Imperative mood.** The description completes "this commit will…": "add", not "added" or
  "adds".
- **Subject under 100 characters**, type and scope included. Measure it with a command
  (`python3 -c "print(len('…'))"`), never by eye. Spend the characters on specifics: name the
  identifier, the code, the direction.
- **The body explains why**: what was wrong before, and what that cost. The diff already shows what
  changed; it can never show what was broken.
- **The scope is a module, package, feature or component**: a name that still means something in a
  year. Never a milestone, a change number, a phase or a plan's name, in the scope or anywhere in
  the message; plans are throwaway, history is not. Never cite a register's decision ID either:
  state the decision in the body, in words, and only where it says something the rest of the body
  does not.

## Making the commit

For the lead: a role proposes the message and commits nothing.

1. List the files of the approved work from the role's report, not from `git status`: the tree holds
   other files too.
2. Run `git status` again right before committing. Tests and hooks can regenerate tracked files;
   none of those belong in the commit unless the report lists them.
3. Never commit a secret: no `.env` file, key, token or credential, even if the tree has one.
4. `git add` the new files of the list, then `git commit -- <pathspec>` naming every file. A
   pathspec commit fails on an untracked file, so the `add` comes first. A pathspec commit takes
   each named file from the working tree, so it cannot stop tracking a file that stays on disk:
   for that, `git rm --cached` it, check that `git diff --cached --name-only` lists only its
   files, and commit with no pathspec.
5. Check the commit: `git show --stat HEAD` lists exactly the report's files, and
   `codewright-check --range HEAD~1..HEAD` has no FAIL. If either does not hold, stop and
   reconcile it instead of amending.
6. Never push.

When the config lists several repositories, take these steps in each one the work touched, with
`git -C <repository>`: one commit per repository, each with its own message.

## When a pre-commit hook fails

Never use `--no-verify`, and never propose it.

On formatting, split the work into two commits, so the feature's diff holds only the feature:

1. Copy each failing file aside.
2. `git checkout HEAD -- <file>`, run the formatter with its write flag on that file, and commit it
   alone with type `style`. That commit holds formatting and nothing else.
3. Copy the reviewed version back, run the formatter again, and commit the work. The formatter is
   deterministic, so this diff shows only the change.

A type-check, lint or test failure is a real problem: it is fixed, never split around. The role that
did the work fixes it. If the errors seem to predate the change, show it: run the same check on the
`HEAD` version of the files and compare the two outputs. Then stop without committing, and take both
outputs to the user.
