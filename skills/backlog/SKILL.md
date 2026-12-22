---
name: backlog
description: Record an idea that does not fit the current master plan, or should wait, in the project's backlog, without starting it or stopping the build. Also how the backlog is laid out and kept. Use when the user raises an idea for later, or asks to note something for after the current plan.
argument-hint: "<the idea>"
---

# Backlog

The backlog keeps the ideas that come up during the work and do not belong to the current master
plan: a feature for later, a refactoring a milestone made visible, a question to revisit. It is not
the decision register, which holds what is settled, nor the status page, which holds the work in
hand.

## Where it is

`paths.backlog` in `.claude/codewright.json`. If the config has no such key, use `backlog.md` in the
folder of `paths.status`, add the key to the config, and tell the user in one line.

## Add an entry

The idea is the text the command was given, or what the user just said. Record it and change
nothing else: start no work on it, spawn nothing, and leave any stage in progress running. Ask one
question only when the idea cannot be stated without it.

Append an entry, numbered after the last one:

```markdown
## B<n>. <the idea in a few words>

- **Added:** <date>, during <the milestone and stage in words, or "between plans">
- **Idea:** <what it is, in the user's terms, with the files or areas it touches if named>
- **Why:** <what it would improve, or the problem it answers>
- **State:** open
```

Answer in one line: the entry's number and title, and that the build carries on.

## Keep it

- **State** is `open`, `planned: <the milestone of the master plan that takes it>`, or
  `dropped: <the user's reason>`. Only the user plans or drops an entry; never delete one.
- **When a master plan is written or revised**, go through the open entries with the user, one at
  a time: take it into the plan, or leave it open.
- **At the end of a plan**, list the open entries to the user, each in one line.
- Give each entry's number its title in words when you mention it: the user does not remember
  the numbers.
