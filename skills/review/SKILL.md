---
name: review
description: Review one stage of the staged build (milestone plan, prepare or refactor, red or characterization tests, build outcome) or an ad hoc scope (commit range, branch, working tree) against the decision register, the conventions and the project's rule files. Writes a review file with a conformance table and ends with FIX, APPROVED or a question for the user.
user-invocable: false
---

# Review

Scope: **$ARGUMENTS**. If it is empty or ambiguous, ask what to review before reading any code.

The project's `.claude/codewright.json` gives every path and command below: `paths`
(master plan, refactoring plan, decisions, status, plans, reviews, rule files), `suites` and
`checker`.

## 1. Kinds of review

The milestone's profile, in the master plan, says which stages run and what each review needs (see
the `stage-loop`'s Profiles). Each kind adds checks to the full review of §3 to §6:

- **Plan review** of `milestone-NN-plan.md` → `milestone-NN-plan-review.md`. Read the milestone,
  every decision it cites, and the code the plan will touch. Check: each change implements what its
  quoted decision says, and no other decision's behaviour; nothing outside the milestone; every
  invariant has a test and a mutation; the milestone's "Done when" is fully covered; each change
  carries everything a fresh coder needs; the open questions are real and not answered by the
  register. There is no code yet: skip §3's runs and §5. The conformance table covers what the plan
  commits to (names, test shapes, commit scopes); a rule it does not yet decide is N/A with that
  reason. In a `refactor` milestone, check instead that every S-number of the milestone is in
  exactly one change, and that each change's boundary is one its own refactoring and the later
  changes' leave in place.
- **Prepare-plan review** of `milestone-NN-change-0-prepare-plan.md` →
  `milestone-NN-change-0-prepare-plan-review.md`. There is no code yet: skip §3's runs and §5.
  Check: every move names the change that needs it, or a smell by S-number and `file:line` that
  stands in that change's way, and the change does need it; nothing reaches past the touched files
  and their direct callers and callees; no move prepares for a feature outside the milestone; the
  coverage list is true (read the tests it cites, and look for the ones it says are missing); the
  plan lines affected are complete. Check `NOTHING TO PREPARE 0` against each change: name what it
  needs and where the code already has it.
- **Prepare or refactor review** → `milestone-NN-change-N-prepare-review.md` or
  `milestone-NN-change-N-refactor-review.md`. Plus: the suite counts equal those before the refactor
  and stay green; `git diff --stat` shows no test file except the mechanical moves the report lists;
  the size limits hold; each move traces to a line of the approved prepare plan (for change 0) or
  of the amendment (for a later change), or in a `refactor` milestone to an S-number of the change,
  and to nothing else; a mutation sweep over the moved code, where a behaviour change must fail a
  test that existed before. In a `refactor` milestone, also: every S-number of the change is resolved at its
  location (read each one); the touched lines meet the conventions; the mutation sweep is killed by
  the change's characterization tests. This is the change's outcome review.
- **Red-test review** → `milestone-NN-change-N-tests-review.md`. A short review: the outcome review
  judges these tests again, on the real code. Skip the mutation sweep, §5 and the conformance table,
  and never build the change to try the tests. Read the new tests while the suites run, and check
  only this: no production file changed; every new test is a strict expected failure that fails on
  its assertion, and the suites stay green; run the new tests with
  the markers ignored (pytest: `--runxfail`) and read each failure, which must be the assertion the
  report names and not an import or a fixture; each test pins a behaviour the plan states, with a
  decision it cites, at a boundary and not an internal; none is green already. In a `fix` milestone,
  the test reproduces the bug as the report describes it.
- **Characterization-test review** → `milestone-NN-change-N-tests-review.md`. Plus: every new test
  passes on the current code, and no production file changed; each pins a boundary the change's
  refactoring does not move, not an internal it renames or splits; coverage of the files the change
  touches, before and after, with every branch the refactoring touches exercised; a mutation sweep
  over those branches, each mutant killed by a test for its own reason. A behaviour the tests
  pin that looks like a bug is a finding for the user, not a reason to change the test.
- **Outcome review** of the coder's uncommitted tree → `milestone-NN-change-N-outcome-review.md`.
  Plus: the report's claims hold (counts, markers removed, mutants killed, "Done when"); the diff
  matches the approved plan, or the deviation is explained; the build's mutation sweep kills what
  the red tests were written to kill. The scope includes the change's red tests, already committed:
  give their commit to the second pass too, and hold them to the rule files here. A behaviour of the
  plan that no test notices when you break it is a finding for the coder, who adds the test or makes
  the weak one stricter.
- **Mechanical changes.** A `mechanical` change that touches only comments and docstrings of Python
  files is proved by `codewright-comment-diff --base <rev>`, which compares the code with all prose
  stripped; for any other mechanical change, read a sample of the diff.
- **Ad hoc review** of a range, branch or working tree → `<YYYY-MM-DD>-<slug>.md` in the reviews
  folder. The full review, with no stage checks.

Stage reviews go in the plans folder.

## 2. Pin the scope

- Resolve it to something fixed: a commit range (`git log --oneline A..B`) or the working tree
  (`git diff` plus untracked files). Record the SHAs, or "working tree at <HEAD>". When the config
  lists `repositories`, pin it in each one, and run the checker in each as the `stage-loop` says.
- Review only that scope. Problems that already existed in the touched files go in a separate
  pre-existing list and do not block.

## 3. Load the reference and run the checks

- **The decision register wins** over every plan and review. Check each cited decision's status: a
  decision in force binds the change; one that is only a target does not yet.
- **The status page**: the current state, the last suite totals.
- **The rule files, read in full in this session, never recalled or summarised:** the conventions
  skill (`${CLAUDE_PLUGIN_ROOT}/skills/conventions/SKILL.md`), each file under `paths.rule_files`,
  and the `CLAUDE.md` of every folder the scope touches. Their headings and bullets are the rows of
  the conformance table. This skill keeps no checklist of its own: a paraphrase drops rules.
- **In this order**, for every stage with code but the red tests: read the diff, spawn the second
  pass and run the mutation sweep; make the small fixes §7 leaves to you; then run the suites, last,
  on the tree you will commit. When the findings call for a `FIX`, send it without running the suites: they would run
  again on the next round.
- **Run, on the tree yourself, never trusting a report:** `suites`, its counts added up and
  compared with the last totals, and the `checker` command on the scope. For a role's uncommitted
  work, `codewright-review-copy` runs both, as the `stage-loop` describes; otherwise run them
  yourself, each command of a `suites` list as its own call, all in one reply. Every FAIL of the
  checker is a finding, and its PASS answers only what a script can decide (an untracked file the
  role's report does not list is the user's, outside the scope: a FAIL on it is no finding, and the
  file stays untouched).
- **The mutation sweep** the profile requires, run yourself with `codewright-mutate` as the
  `mutation-sweep` skill describes. A mutant must fail its test for its own reason:
  read its failure detail; one that crashes the run proves nothing.
- **The role's report** (`milestone-NN-change-N-<stage>-report.md`): its counts, file list and
  claims must match what you ran and what the diff holds.
- A strict expected failure that now passes means its target landed: the marker must come off in
  the same change. A guard that now fails is a regression and blocks.
- Before anything that costs the user money (paid model calls, a paid environment), ask.

## 4. Review

For every finding, read the code and cite `file:line`. Label anything not verified as inferred.

- **Decisions:** does the change follow the decision it implements? Does it contradict another?
  Was anything decided implicitly that should be a decision for the user?
- **Boundaries and contracts** the register states: check each one the scope touches. A changed
  contract must be intended and backed by a decision.
- **The design document**, when the scope builds or changes something it describes: compare them as
  the `design-doc` skill says.
- **Rule files:** go through them rule by rule and fill the conformance table. Never review by feel
  and summarise afterwards.
- **Tests:** every change tested; every new invariant pinned; mutation evidence for each invariant.

## 5. Second pass, in a fresh context

Required in a `feature` or `refactor` milestone. Before writing, spawn **one** `general-purpose`
subagent with a clean context and `model: sonnet`; without a model it inherits yours. Give it only
the scope and this brief, never your findings:

> Read in full `${CLAUDE_PLUGIN_ROOT}/skills/conventions/SKILL.md`, each file of the project's rule
> files (list them), and the `CLAUDE.md` of each folder the scope touches. Change nothing. For the
> scope, go through those files rule by rule, every heading and bullet, and list each violation in
> the added or changed lines with `file:line` and the rule's wording quoted. Say "none found" per
> rule when there is none. Do not report problems that existed before the scope.

Check every item it returns. One you missed becomes a finding; one you disagree with is verified and
dropped with a line saying why. Record "second pass: N extra findings, M confirmed".

## 6. Write the review

English. Sections:

1. **Header**: kind, date, scope (range or working tree at SHA), milestone, change, profile.
2. **Summary**: the verdict in two or three lines, and the blocking findings.
3. **Findings**, most severe first: severity (**B** blocks, **S** fix within this stage, **N**
   note), `file:line`, what is wrong, why (the decision or the rule), the direction of the fix. No
   patches: the role writes the code, except for the small fixes of §7, listed here as "fixed by the
   lead".
4. **Pre-existing problems** in touched files.
5. **Tests**: suite counts, expected-failure changes, mutants, size limits.
6. **Conformance table**, where the profile requires it: one row per rule of the files in §3, with
   the rule in a few words, the verdict (**met**, **violated**, **N/A**) and the evidence
   (`file:line`, a command and its result, or a row of the checker output). N/A needs one clause
   saying why. A table missing a section of a rule file, or with verdicts that have no evidence,
   makes the review incomplete: say so in the summary instead of approving. Under the table, the
   checker output and the second pass's outcome.
7. **Decisions needed**: anything the review cannot settle. Never record a decision in the
   register yourself; the user decides.

## 7. Verdict and hand-off

- **Small findings you fix yourself,** when nothing else needs a `FIX`: a round costs more than they
  do. Small means that behaviour cannot change and no judgement is needed: a name used only inside
  the change, the wording of a comment, a docstring or a message to developers, formatting, a value
  bound to a name, an unused line. It is never a name the plan, the design document or a contract
  gives, nor what a test asserts. Edit the shared tree once the role has handed back, run the
  `checker` and the tests that cover the lines, then the suites as for any stage. If a fix turns out
  not to be small, undo your own edit and send it as a finding. When something else does need a
  `FIX`, put the small findings in it too.
- **Other S or B findings:** resume the role that reported, by its agent ID, with
  `FIX <stage> <change> round <n>`, each finding with `file:line` and the direction of the fix, and
  the review's path. It answers with `READY <stage> <change> round <n+1>`.
- **From round 2 on, check only what the round changed:** each finding, the lines edited since, the
  mutants that had survived and those whose code or tests changed, the checker, and the suites. Do not
  repeat the second pass, the other mutants or the unchanged rows of the conformance table.
- **No S or B left:** the verdict is `APPROVED`. Do not message the role: commit its files yourself and
  check the commit, as "Committing approved work" in the `stage-loop` describes.
- **Decisions needed:** to the user only. Tell the role nothing until the user answers.
- **Round cap:** after two `FIX` rounds on the same stage, stop and take what is still open to the
  user.
- Update the status page: stage, round, verdict, the live agent IDs.
- Tell the user briefly: the verdict, the blocking findings, the decisions needed, and the path
  of the review.
