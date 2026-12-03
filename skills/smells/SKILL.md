---
name: smells
description: The catalogue of 88 code smells and clean-code violations (Fowler's Refactoring and Martin's Clean Code, merged), split into nine groups, with the report format a smell scout returns. Use when surveying code for refactoring or when a refactoring plan cites a smell by its S-number.
user-invocable: false
---

# Code smells

Each smell has a stable ID, `S1` to `S88`. Plans, reports and reviews cite a smell by its ID and
name: `S21 Magic Numbers`. The descriptions live in one file per group:

| Group | Smells | File |
|---|---|---|
| 1 Naming and readability | S1–S7 | `${CLAUDE_PLUGIN_ROOT}/skills/smells/groups/1-naming.md` |
| 2 Functions and methods | S8–S17 | `${CLAUDE_PLUGIN_ROOT}/skills/smells/groups/2-functions.md` |
| 3 Duplication and unnecessary complexity | S18–S25 | `${CLAUDE_PLUGIN_ROOT}/skills/smells/groups/3-duplication.md` |
| 4 Data and state management | S26–S34 | `${CLAUDE_PLUGIN_ROOT}/skills/smells/groups/4-data-and-state.md` |
| 5 Class design and responsibilities | S35–S52 | `${CLAUDE_PLUGIN_ROOT}/skills/smells/groups/5-classes.md` |
| 6 Control flow and dependencies | S53–S62 | `${CLAUDE_PLUGIN_ROOT}/skills/smells/groups/6-control-flow.md` |
| 7 Comments and documentation | S63–S68 | `${CLAUDE_PLUGIN_ROOT}/skills/smells/groups/7-comments.md` |
| 8 Build, environment and testing | S69–S79 | `${CLAUDE_PLUGIN_ROOT}/skills/smells/groups/8-build-and-tests.md` |
| 9 Additional design heuristics | S80–S88 | `${CLAUDE_PLUGIN_ROOT}/skills/smells/groups/9-heuristics.md` |

Read a group's file in full before judging code against it.

## Smells and the conventions

The `conventions` skill and these smells overlap (function length, magic values, comments, names).
Where both cover the same ground, the conventions' threshold and wording win: a long function is
judged by the conventions' ~30 and ~50 LOC, a comment by its rules. Report such a finding once,
citing both: `S8 Long Function; conventions: Functions`. A convention violation that no smell
covers is still a finding: cite the convention alone.

## Judging a smell

A smell is a reason to look, not a verdict. Report it only when you can say what it costs here: what
a reader cannot see, what a change would have to touch, what breaks at a boundary. A pattern that
the project's `CLAUDE.md` or decision register prescribes is not a smell in this project.

Smells that need history (S36 Divergent Change, S37 Shotgun Surgery, S77 Failure Patterns Not
Investigated) are judged from `git log`, not from one reading of the code.

## Report format

A scout's report is one table, then a short summary. One row per finding:

| ID | Smell | Location | Evidence | Cost | Severity |
|---|---|---|---|---|---|
| S15 | Multiple Levels of Abstraction in One Function | `src/orders/checkout.py:40-92` | `place_order` validates input, builds SQL and formats the email | three reasons to change one function | high |

- **Location**: `file:line` or `file:start-end`, never a whole folder.
- **Evidence**: what in the code shows it, in one sentence.
- **Cost**: what it costs here, in one clause.
- **Severity**: `high` (blocks understanding or a likely change), `medium`, `low` (cosmetic).

After the table: the smells of your groups you checked and found none of, as a list of IDs, and
the files you read. A smell left unchecked must be named, with why.
