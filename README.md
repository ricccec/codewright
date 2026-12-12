# codewright

An opinionated Claude Code plugin for bringing structure, discipline, and maintainability to complex software projects.

> Handle with care: once unleashed onto your codebase, codewright can work for hours without human intervention. It might drain your weekly budget in a few sessions and make your token count explode.

If you think you know what you're doing, jump to [Getting Started](#getting-started) or learn about codewright's [workflow](docs/workflow.md). Keep reading otherwise.

## The problem with coding agents

AI coding tools dramatically lower the cost of producing code. But generating code and producing working, maintainable software are two very different things.

Kent Beck describes this as **Features vs. Futures**.

[![Kent Beck: Software Engineering in the Age of AI](https://img.youtube.com/vi/F8fBgDCf2Y4/0.jpg)](https://www.youtube.com/watch?v=F8fBgDCf2Y4)

Every project starts with zero features and a virtually unlimited number of possible futures: things you could build, change, or experiment with. Every feature you add consumes some of those possibilities. Constraints accumulate, changes become harder, and eventually you reach a point where implementing a new feature means breaking something else.

*You've run out of futures.*

AI makes this problem considerably worse. What used to take a team of developers years to achieve can now be accomplished by a swarm of coding agents in a few days.

**The answer isn't to stop building features. It's to alternate between expanding the system with new functionality and consolidating its design to preserve future flexibility.** In other words, don't just keep adding features. Make room for the next ones.

This is the fundamental idea behind codewright. Read more in [the ideas behind codewright](docs/manifesto.md).

## Getting started

### Requirements

- Claude Code with plugin support (tested on 2.1.337).
- Python 3.10+ (`python3` on your `PATH`).
- A git repository with a clean working tree.

codewright works with codebases in any language, but its conformance checker currently analyzes
Python code; other languages rely on commit checks, new-file checks, and independent agent reviews.
During the initial setup, the lead offers to chain your own linter after it. The default proposed
test command is `pytest`.

### Installation

From GitHub:

```sh
claude plugin marketplace add ricccec/codewright
claude plugin install codewright@codewright
```

### Start a session

```sh
# Feature development
claude --agent codewright:arch

# Codebase refactoring
claude --agent codewright:refactor
```

Describe what you want to build or improve. codewright will help define the scope, establish a plan, and coordinate the work.

See the [installation guide](docs/installation.md) to load codewright without installing it. If something looks off, please check our [Troubleshooting](docs/troubleshooting.md).

## How it works

codewright treats software development as a sequence of small, independently reviewable units of work.

A project is organized into **steps**, each containing one or more **groups**. Each group goes through a controlled development cycle:

```mermaid
flowchart-elk TD
    A["1. PLAN<br/>Define the step's groups and acceptance criteria"]
    B["2. PREPARE<br/>Refactor w/o changing behavior, to make the upcoming change easier"]
    C["3. TEST<br/>Write failing tests"]
    D["4. BUILD<br/>Implement the functionality until the tests pass"]
    E["5. REVIEW<br/>Independent verification"]
    F{"Approved?"}
    G["FIX<br/>Address review findings"]
    H["COMMIT<br/>Accept the changes"]

    A --> B --> C --> D --> E --> F
    F -->|No| G --> E
    F -->|Yes| H
```

Groups are handled by small teams of specialized agents, orchestrated by an architect who reports to you. The architect maintains the master plan, tracks progress, and records important decisions.

Work can be rejected and sent back for corrections, with **up to two fix rounds before unresolved issues are handed back to you.**

See the [workflow documentation](docs/workflow.md) for more details.

> codewright is designed for complex development tasks, not every coding session.
> Its workflow introduces additional agents, reviews, tests, and coordination overhead. This costs time and tokens.

## Contributing

The plugin itself uses only the Python standard library. Its test suite requires pytest.

```sh
python3 -m venv .venv
.venv/bin/pip install pytest

PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q
```

## License

MIT
