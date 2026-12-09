# codewright

An opinionated Claude Code plugin for bringing structure, discipline, and maintainability to complex software projects.

> Handle with care: once unleashed onto your codebase, codewright can work for hours without human intervention. It might drain your weekly budget in a few sessions and make your token count explode.

If you think you know what you're doing, jump to [Getting Started](#getting-started) or learn about codewright's [workflow](#the-workflow). Keep reading otherwise.

## The problem with coding agents

AI coding tools dramatically lower the cost of producing code. But generating code and producing working, maintainable software are two very different things.

Kent Beck describes this as **Features vs. Futures**.

[![Kent Beck: Software Engineering in the Age of AI](https://img.youtube.com/vi/F8fBgDCf2Y4/0.jpg)](https://www.youtube.com/watch?v=F8fBgDCf2Y4)

Every project starts with zero features and a virtually unlimited number of possible futures: things you could build, change, or experiment with. Every feature you add consumes some of those possibilities. Constraints accumulate, changes become harder, and eventually you reach a point where implementing a new feature means breaking something else.

*You've run out of futures.*

AI makes this problem considerably worse. What used to take a team of developers years to achieve can now be accomplished by a swarm of coding agents in a few days.

The answer isn't to stop building features. It's to alternate between expanding the system with new functionality and consolidating its design to preserve future flexibility. In other words, don't just keep adding features. Make room for the next ones.

This is the fundamental idea behind codewright.

## How it works

To embrace AI-assisted development without abandoning engineering discipline, two things are needed:

- A [**philosophy of software design**](https://web.stanford.edu/~ouster/cgi-bin/aposd2ndEdExtract.pdf) that acts as a guiding principle: an understanding of what good code [looks like](/skills/conventions/SKILL.md), what bad code [smells like](/skills/smells/SKILL.md), and how to keep a codebase maintainable.
- A [**structured development workflow**](#the-workflow), designed to tackle complex applications and large codebases without letting software entropy take over.

## The philosophy

More code should not automatically mean more complexity, more technical debt, or less control over the system.

codewright draws inspiration from a few established software engineering principles. These aren't new ideas, but in the age of AI slop and vibe coding, they're more necessary than ever.

### Clean Code

Here's a simple, irrefutable fact of life: code is read far more often than it's written. Old code is read for [fun](https://github.com/munificent/vigil), [learning](https://fabiensanglard.net/second_reality/) and fixing bugs. And before you can write *new* code, you need to read (and understand) the code you're building on top of.

A sound [aesthetic of code](https://www.oreilly.com/library/view/clean-code-a/9780136083238/) should therefore serve primarily the people who will have to understand, modify, and maintain it later. Meaningful names, clearly communicated intent, focused responsibilities, well-designed abstractions, and manageable complexity matter.

> codewright treats readability and maintainability as engineering concerns rather than cosmetic preferences.

### Refactoring

[Refactoring](https://martinfowler.com/books/refactoring.html) is a bit like stretching: it's the thing you should do before the thing you want to do.

In the short term, stretching might seem pointless and annoying. A waste of time that's keeping you from the actual workout. But you know the truth: stretching is what helps you keep exercising, day after day, without breaking yourself.

So stretch before you exercise, and refactor before you implement a new feature.

> codewright treats refactoring as an integral part of the software development cycle, not something to postpone until the codebase becomes unmanageable. Every new feature starts with a round of refactoring.

### Test-Driven Development

Tests aren't just a safety net added after implementation. They're an explicit part of the development process and a means of communicating intent: they define what the implementation should do before the implementation is built.

They're also what gives us the confidence to refactor and change existing code without introducing regressions.

> codewright [puts tests ahead of implementation](https://www.amazon.com/dp/0321146530). The job isn't done until all tests are green.

## Design goals

codewright is opinionated by design.

Its conventions aim to enforce a few fundamental properties:

- **Incremental development:** Prefer small, understandable changes over massive implementation sessions.
- **Behavior preservation:** Refactoring must not silently introduce functional changes.
- **Test-driven development:** New functionality must be backed by tests before implementation.
- **Independent verification:** Never assume that an agent's claim is sufficient evidence.
- **Preserving optionality:** Keep the codebase easy to change and extend as requirements evolve.
- **Explicit approval:** Nothing is considered complete until reviewed.
- **Traceability:** Maintain a record of decisions, progress, and outstanding work.
- **Human oversight:** Keep the user in control of important decisions and unresolved disagreements.

### Limitations and trade-offs

codewright is designed for complex development tasks, not necessarily for every coding session. Its workflow introduces additional agents, reviews, tests, and coordination overhead. This costs tokens and time.

It's intended for situations where the cost of introducing architectural problems, regressions, or unmanageable complexity outweighs the overhead of a more disciplined process. For a typo, a one-line bug fix, or a small isolated change, this is probably overkill.

And, of course, the workflow is only as good as the requirements, tests, and architectural guidance it receives. **Human judgment remains essential.**

## Getting started

### Requirements

- Claude Code with plugin support. codewright is tested on 2.1.337.
- Python 3.10 or later as `python3` on your `PATH`: the conformance checker, the mutation runner
  and the gate that runs the checker on every agent's report are Python scripts, standard library
  only.
- A git repository: each agent commits its own approved work. Start from a clean working tree, or
  a branch of its own.

codewright works on a codebase in any language, but its conformance checker reads only Python code.
In other languages it checks the commit messages and the new files; the reviews check the rest, and
setup offers to chain your own linter after it. The default test command it proposes is pytest's.

### Installation

From GitHub:

```sh
claude plugin marketplace add ricccec/codewright
claude plugin install codewright@codewright
```

Or clone it and load it for one session without installing:

```sh
git clone https://github.com/ricccec/codewright.git
claude --plugin-dir codewright
```

To uninstall:

```sh
claude plugin uninstall codewright@codewright
claude plugin marketplace remove codewright
```

### What it adds to your repository

The first time a lead runs, it proposes a setup and writes nothing until you agree:

- `.claude/codewright.json`, the project config: where the artifacts live, the test command, the
  checker command.
- The artifacts, under `docs/codewright/` by default (or `doc/codewright/` when the repository
  uses `doc/`): the plan, the decision register, the status page, and the step plans, reports and
  reviews. A repository that already has such files keeps them.
- Tests for the rules a script can check, added to your own suites when you agree to them.
- One commit per approved unit of work.

Uninstalling the plugin leaves these in place; delete `.claude/codewright.json` and the artifacts
folder to remove them.

### Developing codewright

The plugin itself needs only the standard library. Its own tests need pytest:

```sh
python3 -m venv .venv && .venv/bin/pip install pytest
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q
```

## Usage

codewright currently provides two entry points:

```sh
# Feature development
claude --agent codewright:arch

# Codebase refactoring
claude --agent codewright:refactor
```

If something looks off, see [Troubleshooting](docs/troubleshooting.md).

### Architect

Tell the architect what you want to build. It will work out the master plan with you, one step at a time, delegate the planning and implementation of each step, and keep you informed of progress.

You can also ask it to resume existing work. It reads the project status page and tells you where things stand.

### Refactoring lead

Tell the refactoring lead what part of the codebase you want to improve. It will ask you to define the scope and propose how many scouts to spawn for the initial survey before getting to work.

## The workflow

codewright organizes development into *steps*, and each step into small, independently reviewable units of work called *groups*.

Each group is handled by a small team of specialized agents, orchestrated by an architect who reports to you. Think of them as a software development team following an established engineering process.

Each step starts with a plan, then each of its groups follows a controlled sequence:

1. **Plan:** Once per step, the architect delegates the step to a coding agent, which breaks it into groups and drafts their implementation plan. The architect reviews and approves it.
2. **Prepare:** The groundworker reads the plan and refactors the relevant existing code so the implementation is easy to make, without changing its behavior.
3. **Test:** The test-writer creates tests describing the expected behavior, as defined in the plan. These tests must initially fail.
4. **Build:** A fresh coding agent implements the functionality until the tests pass.
5. **Review:** The architect independently evaluates the result, verifies the tests, and checks compliance with the plan and project conventions.
6. **Approve:** Only after explicit architectural approval can the changes be committed.

The architect maintains the *master plan*, tracks progress, records important decisions, and remains responsible for the overall integrity of the implementation.

> Agents communicate through explicit status reports. Work can be rejected and sent back for corrections, with up to two fix rounds before the architect hands the decision back to you.