---
name: project-setup
description: What a lead does the first time it runs on a repository - the project config, the conflicts between codewright's rules and the project's, a baseline review, the fitness-function tests, a smoke run, a notification, the output style and the cache lifetime - each proposed to the user and built only once they agree. Invoked by a lead when the project has no config or its status page no Setup section.
user-invocable: false
---

# Project setup

Run it when the project has no `.claude/codewright.json`, or when its status page has no `Setup`
section. Propose each part with what the repository already has, explain why it matters, and build
it only once the user agrees; a part the user declines is recorded as declined, not asked again.
Record the outcome of every part under `Setup` on the status page. Setup files are tooling: you may
write them, and you commit them only when the user asks.

The status page opens with the guard in
`${CLAUDE_PLUGIN_ROOT}/skills/project-setup/status-guard.md`, above everything else, with your own
lead's name in it. A session that runs without the plugin still reads this page and would take
its next step as a task, without the roles or the gate; the guard stops only that, and leaves such
a session free for any other work the user asks of it.

## 1. The config

The project's `.claude/codewright.json`, from `${CLAUDE_PLUGIN_ROOT}/templates/codewright.json`.
Explain each key as you fill it and propose a value.

Before you propose a path, look for the artifacts of a workflow the repository already runs: a
decision register (a `decisions.md`, headings numbered like `D12`), a status page, a master plan, a
folder of plans or reviews. Search the docs folders and the `CLAUDE.md` files that point at them.
An artifact that exists is the one the key names: propose its path, not a new file beside it. A
second register would start empty and win over the one that holds the project's decisions. New
decisions continue the existing numbering, and the `Setup` section and the guard go on the
existing status page.

For an artifact that does not exist yet, the template keeps it under `docs/codewright/`. Follow the
repository's own documentation folder instead: if it has `doc/` and no `docs/`, propose
`doc/codewright/`. Name what you found and what you propose for each key, and write no artifact
until the user confirms it.

Ask whether the user wants codewright's files committed with the project. Then run `git check-ignore
-v` on `.claude/codewright.json` and on each artifact path you propose. If the `.gitignore` matches
the answer, move on; if not, name the mismatch (the rule that ignores a file the user wants
committed, or a file that would be committed against their wish) and propose the change. A file
inside an ignored folder needs the folder's contents ignored instead, `**/.claude/*` in place of
`**/.claude`, before `!**/.claude/codewright.json` can bring it back. A committed config holds paths
relative to the repository; one outside it, such as the user's global `CLAUDE.md`, works only on
this machine: say so. Whatever the answer, propose ignoring the plans folder: its milestone plans,
reports and stage reviews are throwaway, and it is never committed unless the user asks for that
specifically. Record the answer under `Setup`.

| Key | What it is |
|---|---|
| `paths.master_plan` | the architect's master plan: one short entry per milestone, each with its profile |
| `paths.refactor_plan` | the refactoring lead's master plan |
| `paths.decisions` | the decision register; it wins over every plan and review |
| `paths.status` | the status page: setup, milestone, profile, change, stage, round, live agent IDs, suite totals |
| `paths.history` | the milestone history: one line of numbers and short facts per finished milestone, written by `codewright-history`. Without the key, `history.jsonl` beside the status page |
| `paths.backlog` | ideas raised during the work that wait for a later plan (the `backlog` skill) |
| `paths.design` | optional: the design document, which shows an interface or a data structure in code before it is built (the `design-doc` skill); added when the first one is written |
| `paths.plans`, `paths.reviews` | where milestone plans, reports and reviews are written |
| `paths.rule_files` | the project's rule files, read in full by every role and every review |
| `suites` | the command that runs every test suite and prints the counts and the failures, or a list of commands that together do, each safe to run beside the others |
| `checker` | a command that exits non-zero when a change breaks a rule a script can decide; the report gate runs it on every role's report. The default, `codewright-check --range HEAD..HEAD --working-tree`, checks uncommitted work against the conventions and the commit rules. Its code rules read Python only; in other languages it checks commits and files, so a project with its own linter names it here, chained after it |
| `checker_disable` | optional: the IDs of the checker's rules the project overrides (part 2). Each one reports N/A with the reason, and an ID the checker does not know stops it with an error |
| `smoke` | optional: the command of the smoke run (part 5) |
| `smoke_every` | optional: the smoke gate's cadence, in milestones |
| `repositories` | optional: the git repositories the work spans, relative to this one (`"."` for itself); without it, this repository alone. The report gate runs `checker` in each |
| `max_streams` | optional: how many milestones may run side by side, each in a worktree of its own (the `streams` skill); without it, one after the other. Not with `repositories` |
| `stream_setup` | optional: a command run in each new worktree to add what git does not hold, such as an `.env` or the dependencies; `CODEWRIGHT_MAIN_CHECKOUT` names the main checkout |
| `notify` | optional: a command run when the lead or a permission prompt needs the user (part 6); it gets the message in `CODEWRIGHT_NOTIFICATION` |

When the work spans sibling repositories (a `CLAUDE.md` that names them, a workspace of separate
checkouts), propose `repositories`, with this one included if work lands here too; the config and
the artifacts stay in this one. A role edits a sibling only if the session can reach it: check
that `permissions.additionalDirectories` in `.claude/settings.local.json` lists each one, and
propose adding those it lacks. Without that, a role's edit there waits on a prompt it cannot answer.

Time the suites before you propose `suites`. Claude Code moves a role's command to the background
after 180 seconds, and the role then pays for every turn it spends waiting. Under that, propose one
command. Over it, propose a list: one command per suite, or per part of a slow one, each under 180
seconds where the suites allow it. The commands of a list run at the same time, so first check that
they share no port, database, build folder or output file; then run them once one after the other
and once together, and propose the list only if every count is the same. If it is not, keep one
command and tell the user why. A script that runs every suite in turn may first need an argument that
picks one: propose that change with the list.

Then find the command that runs part of the tests, such as one file or the cases whose name matches.
The roles use it while they work and for every mutant, so without one each mutant pays for the full
suites. If the project's test command takes no such argument, propose adding one. Try it on one test
file and check that it runs only that file, then record it under `Setup`.

When you propose `repositories`, also find which depend on which, from their manifests and imports,
and the command that runs the suites of one alone. Record both under `Setup`: a review runs only the
suites of the repositories a stage changed and of those that depend on them.

Record under `Setup` the time measured, the date, and
whether `suites` is one command or a list and why.

When the repository holds code in a language other than Python, say so before you propose
`checker`: the conventions still apply, but no script will check the code against them, only the
reviews will. Propose the project's own linter and type checker for that language, chained with
`&&` after `codewright-check`, and name which conventions each one covers.

## 2. The rules

Compare codewright's rules with the project's, and settle each conflict with the user before any
stage runs. A conflict found later surfaces as a role following one rule while the review or the
report gate flags it.

- **Codewright's side:** the `conventions` and `commit-rules` skills (invoke `commit-rules`: the
  leads do not preload it), and the checker's rules, which every run of `codewright-check` prints
  with their statements.
- **The project's side:** every `CLAUDE.md` (the user's global one, the repository's and each
  folder's), the rule files, the linter and formatter config, and the recent commit messages
  (`git log -50 --format=%B`), which show the practice no file writes down.

A rule only one side has is no conflict: the project's rules add to codewright's. For each conflict,
say what each side says with its `file:line` and what a role would do differently under each, then
offer the project's rule, codewright's, or a merged one, with your recommendation. A user rule the
workflow already meets is named, not asked.

"Commit only when the user asks" is the exception: ask whether you may commit the work
you approve, without pushing, and record the answer under `Setup`. The roles never commit. Claude
Code's permission check reads only the user's messages in the session, not the register: without the
user's own yes, it may block your commit.

The project's own agents and skills are not part of the workflow, even where one has the name or
the job of a codewright piece: a stage spawns only the `codewright:` roles and uses only
codewright's skills.

Record each resolution in the register as a decision, since the register wins over every rule
file. When the project's rule wins over one the checker decides, add that rule's ID to
`checker_disable`, so the gate does not deny a report for following the project. A conflict the
user leaves open stays open on the status page, and no role is spawned until it is settled.

## 3. The baseline review

A review of the code as it is, written to `<reviews>/<YYYY-MM-DD>-baseline.md`, that later reviews
compare against: the modules and what each owns, the files and functions over the conventions'
size limits, the test suites with their counts and what they leave uncovered, the boundaries the
code keeps or breaks, and the debt worth a milestone of its own. Name each finding with `file:line`.

On a codebase over about 3,000 lines, propose that read-only agents do the reading, one per module
in parallel, and that you merge their reports. Spawn them as `general-purpose` with
`model: sonnet`: without a model they inherit yours. Say how many agents, and what reading it in
your own session would cost instead: every later turn of the setup and the planning re-reads it.
Each agent's prompt names its module and the absolute paths of the conventions skill
(`${CLAUDE_PLUGIN_ROOT}/skills/conventions/SKILL.md`) and of each file under `paths.rule_files`,
for it to read in full; never summarise a rule in the prompt, since a paraphrase drops rules.

Under the refactoring lead, skip this part: its smell survey writes the baseline from the same
reading. Record it under `Setup` as "written by the smell survey", and write the fitness functions'
architecture tests after the survey, once the register states the boundaries.

## 4. The fitness functions

Tests of the design, not of behaviour, in the project's own test framework:

- **A size budget.** One test that measures every file and function against the conventions'
  limits and holds an allowlist of those over them today, each with its recorded size. It fails
  when a listed entry grows, or when a new one goes over. An entry that shrinks has its size lowered
  in the same change; one that drops under the limit leaves the list. Nobody raises a recorded
  size, and the roles stop and ask instead. Before writing it, list the files that may be tooling
  rather than product (`scripts/`, `tools/`, a file nothing in the product imports) and ask the
  user which are; the budget skips those, and the test names each skipped path with its reason.
  Propose one allowlist file per subproject, or per top-level source folder in a single
  application, all read by the one test: nearly every milestone edits the allowlist, and two that
  must edit the same file cannot run side by side (part 9).
- **Architecture tests** for each boundary the register states: what may import what, what a layer
  may not know. A boundary the code breaks today is a strict expected failure naming the decision,
  so the milestone that fixes it removes the marker.

When the config lists `repositories`, the tests live in this repository and measure every repository
in its language: one allowlist, run by `suites`. A milestone that shrinks a sibling's entry then
commits the lowered size here too. A repository in another language gets its own size budget and
architecture tests, in its own framework: function sizes and imports need that language's parser.
Say which repositories each test covers.

## 5. The smoke run

A command that starts the system as a user meets it and runs a few end-to-end scenarios, each
printing what it checked, and that compares its numbers with the last run's. Propose the scenarios
from what the system does; keep them few and fast. The `stage-loop` runs it every `smoke_every`
milestones, and after any milestone you name. A scenario that calls a paid service needs the user's
yes before each run.

## 6. The notification

Ask whether the user wants a signal when the session needs them. Propose a sound together with a
desktop notification that shows the message, so a user away from the terminal both hears it and
sees why; offer a sound alone, a chat message or nothing as alternatives.
Write the command as `notify`. The lead runs it with `codewright-notify` when the work waits for the
user, and the plugin's Notification hook runs it for a permission prompt.

## 7. The output style

Propose the built-in Concise output style for the sessions in this repository: a lead reports at
every stage, and the user reads each report. Write `"outputStyle": "Concise"` to
`.claude/settings.local.json`, keeping the keys it already has. It leaves the user's other
repositories on their own style.

## 8. The cache lifetime

Propose the 1-hour prompt cache for the main conversation. With the 5-minute default of an API key,
a cloud provider or a subscription on usage credits, a lead that waits longer than that for a role
writes its whole context to the cache again when it wakes. Tell the user the other side too: a
1-hour cache write costs 2 times the input price and not 1.25, so sessions with no long waits pay a
little more. A subscription within its included usage already has 1 hour; there the setting only
keeps it once usage credits start.

Write `"promptCacheTtl": "1h"` to `.claude/settings.local.json`, keeping the keys it already has. It
needs Claude Code 2.1.242 or later. Leave `subagentPromptCacheTtl` alone: for the roles 1 hour
cost as much as it saved.

Record under `Setup` that the setting awaits its check. In the next session, read the
`cache_creation` counts of that session's transcript: the writes belong under
`ephemeral_1h_input_tokens`, and `ephemeral_5m_input_tokens` stays at 0. Record the result. If the
writes still go to 5 minutes, tell the user; behind a Claude apps gateway its administrator sets
the lifetime, so that is who to ask.

## 9. Streams

Skip this part during the first setup, unless the user asks for it: it is offered once a master plan
has two milestones that could run side by side, as `lead-conduct` says. It does not work with
`repositories`. Streams run such milestones at the same time, each in a worktree of its own (the
`streams` skill). Tell the user both sides: the lead waits on a
role most of the time, so two streams may finish close to twice as fast, but they spend the usage
window faster and load the machine with two sets of suites.

If the user wants them, first look for the files that would keep milestones apart: list the ones
most commits change, with `git log -200 --name-only --format= | sort | uniq -c | sort -rn`, and those
that name every source file, such as an IDE project. The `streams` skill says what to do about each.
A single size allowlist is the usual one: propose splitting it as part 4 says. The suites must also
share no fixed path, port or database: a temporary file with a constant name breaks two runs at once.
Propose what has to change as one small milestone, landed before the trial.

Then test it before you turn it on:

1. Propose `stream_setup`, if a fresh checkout cannot run the suites: what git ignores and the suites
   need (`git status --ignored --short` lists the candidates). Copy or link files such as an `.env`,
   which stay out of git and are never printed. Install the dependencies anew, or link them only if
   they do not point back at the project: an environment with the project installed in editable mode
   runs the main checkout's code from every worktree.
2. Run `codewright-stream trial --break <file>`, naming a source file the suites cannot pass without.
   It runs the suites in one fresh worktree, in two at once, and once more with that file broken, and
   removes the worktrees. That is three times the suites' length: ask first if they are slow or cost
   money.
3. Read the counts of every run. All must equal the project's own, skipped tests included: a worktree
   that lacks something may skip tests instead of failing.

Propose `"max_streams": 2` only when the counts are equal, the trial says `isolated`, and two at once
took less than about 1.5 times one alone. At 2 times, the suites gain nothing from running together.
Otherwise leave the key out and tell the user what stands in the way: a shared port, database or
folder, or suites that already use the whole machine. Go above 2 only when the user asks, after two
have worked on real milestones.

When you propose it, say in the same question what a yes lets you do: commit each stage
you approve on a local branch per milestone, and land each finished milestone on the branch the main
checkout is on, without pushing. One yes covers it all for this session; do not ask again when the
first stream opens.

Record under `Setup` the date, the counts, the times and the decision, a no included. After a yes, add
what each milestone needs and touches to the master plan, as the `streams` skill describes, for the
user to approve.
