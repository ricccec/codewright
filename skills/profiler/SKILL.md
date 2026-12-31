---
name: profiler
description: Show what the lead and the roles spent this session's time on - the model, full suites, some tests, mutation testing, checks, waiting - and suggest one change when a kind of command stands out. Changes nothing. Use when the user asks why a build is slow or where the time went.
argument-hint: "[--since <time>] [--session <id>]"
---

# Profiler

Arguments: **$ARGUMENTS**. Empty means the whole current session. A time in plain words, such as
"the last two hours", becomes `--since` with an ISO time. "This milestone" is the start time noted
on the status page.

Run `codewright-time` with those arguments. Change nothing, and run no suite to measure it.

## Answer

- The verdict line, the table and its legend as printed, markers included.
- One or two sentences on what took the time, with its cause if the slowest calls or the way the
  project runs its tests show it. Say it is a guess when it is one.
- On `STANDS OUT`, the one change you recommend, such as an argument that runs part of the tests,
  suites that run side by side, or a slow test to speed up. If the status page's `Setup` section
  shows it was already suggested, say so, with the user's answer. Make the change only if the user
  agrees.
- On `NOTHING STANDS OUT`, say so and recommend nothing. On `NO TIMING`, give the reason it printed.

The shares are approximate, since commands are sorted by their text, and only one session is
counted: say so if the user compares sessions or draws a fine distinction from them.
