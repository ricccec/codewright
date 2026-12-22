<div align="center">

<img src="docs/assets/codewright-banner.png" alt="Codewright: an opinionated Claude Code plugin for complex software projects" width="100%">

[Install](#install) • [Getting started](#getting-started) • [How it works](docs/workflow.md) • [Manifesto](docs/manifesto.md) • [FAQ](docs/faq.md)

</div>

---

### Table of Contents
- [Introduction](#introduction)
- [The problem with coding agents](#the-problem-with-coding-agents)
- [Install](#install)
  - [Requirements](#requirements)
- [Getting started](#getting-started)
- [How it works](#how-it-works)
- [Contributing](#contributing)
- [Docs](#docs)
- [License](#license)

# Introduction

**Codewright** is an opinionated Claude Code plugin for bringing structure, discipline, and maintainability to complex software projects.

> [!CAUTION]
> Handle with care: once unleashed onto your codebase, codewright can work for hours without human intervention. It might drain your weekly budget in a few sessions and make your token count explode.

If you think you know what you're doing, jump to [Getting started](#getting-started) or learn about codewright's [workflow](docs/workflow.md). Keep reading otherwise.

# The problem with coding agents

AI coding tools dramatically lower the cost of producing code. But generating code and producing working, maintainable software are two very different things.

Kent Beck describes this as **Features vs. Futures**.

[![Kent Beck: Software Engineering in the Age of AI](https://img.youtube.com/vi/F8fBgDCf2Y4/0.jpg)](https://www.youtube.com/watch?v=F8fBgDCf2Y4)

Every project starts with zero features and a virtually unlimited number of possible futures: things you could build, change, or experiment with. Every feature you add consumes some of those possibilities. Constraints accumulate, changes become harder, and eventually you reach a point where implementing a new feature means breaking something else.

*You've run out of futures.*

AI makes this problem considerably worse. What used to take a team of developers years to achieve can now be accomplished by a swarm of coding agents in a few days.

**The answer isn't to stop building features. It's to alternate between expanding the system with new functionality and consolidating its design to preserve future flexibility.** In other words, don't just keep adding features. Make room for the next ones.

This is the fundamental idea behind codewright. Read more in [the ideas behind codewright](docs/manifesto.md).

# Install

```sh
claude plugin marketplace add ricccec/codewright
claude plugin install codewright@codewright
```

See the [installation guide](docs/installation.md#try-it-first) to load codewright without installing it. If something looks off, please check our [Troubleshooting](docs/troubleshooting.md).

### Requirements

- Claude Code with plugin support (tested on 2.1.337).
- Python 3.10+ (`python3` on your `PATH`).
- A git repository with a clean working tree.

> [!IMPORTANT]
> codewright works with codebases in any language, but its conformance checker currently analyzes
> Python code; other languages rely on commit checks, new-file checks, and independent agent reviews.
> During the initial setup, the lead offers to chain your own linter after it. The default proposed
> test command is `pytest`.

# Getting started

```sh
# Feature development
claude --agent codewright:arch

# Codebase refactoring
claude --agent codewright:refactor
```

Describe what you want to build or improve. codewright will help define the scope, establish a plan, and coordinate the work. See the [FAQ](docs/faq.md) if you're not convinced yet.

# How it works

codewright treats software development as a sequence of small, independently reviewable units of work.

A project is organized into **milestones**, each containing one or more **changes**. Each change goes through a controlled development cycle:

```mermaid
flowchart-elk TD
    P["Project"]
    P --> S1["Milestone 1"]
    P --> S2["Milestone 2"]
    P --> S3["Milestone 3"]

    S1 --> G11["Change 1"]
    S1 --> G12["Change 2"]
    S1 --> G13["Change 3"]

    G11 --> I1["Implementation"]
    G11 --> I2["Tests"]
    G11 --> I3["Review"]
```

Changes are handled by small teams of specialized agents, orchestrated by an architect who reports to you. The architect maintains the master plan, tracks progress, and records important decisions.

```mermaid
flowchart-elk TD
    H(["You"])
    A["Architect"]
    R["Specialized agents"]
    C[("Your codebase")]

    H <--> A
    A --> R
    R <--> C
    A -->|"Plan · Progress · Decisions"| H
```

Work can be rejected and sent back for corrections, with **up to two fix rounds before unresolved issues are handed back to you.**

See the [workflow documentation](docs/workflow.md) for more details.

> [!TIP]
> codewright is designed for complex development tasks, not every coding session.
> Its workflow introduces additional agents, reviews, tests, and coordination overhead. This costs time and tokens.

# Contributing

The plugin itself uses only the Python standard library. Its test suite requires pytest.

```sh
python3 -m venv .venv
.venv/bin/pip install pytest

PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q
```

# Docs

1. [Installing codewright](docs/installation.md)
2. [The codewright workflow](docs/workflow.md)
3. [The ideas behind codewright](docs/manifesto.md)
4. [Frequently asked questions](docs/faq.md)
5. [Troubleshooting](docs/troubleshooting.md)

# License

MIT
