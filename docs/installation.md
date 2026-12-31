# Installing codewright

codewright is a Claude Code plugin. It adds two lead agents and the specialised subagents they
coordinate. This page covers what you need, how to install it or try it without installing, what it
adds to your repository, and how to remove it.

## Requirements

- Claude Code with plugin support. codewright is tested on 2.1.337.
  It works best in auto mode, Claude Code's default: in other modes, its agents may stop to ask for
  permissions, and the check on their reports is less strict.
- Python 3.10 or later as `python3` on your `PATH`: the conformance checker, the mutation runner and
  the gate that runs the checker on every agent's report are Python scripts, standard library only.
- A git repository: the lead commits each piece of work it approves. Start from a clean working tree, or a
  branch of its own.

codewright works on a codebase in any language, but its conformance checker reads only Python code.
In other languages it checks the commit messages and the new files, and the reviews check the rest;
setup offers to chain your own linter after it. The default test command it proposes is pytest's.

## Try it first

You can clone codewright from GitHub and load it for one session without installing. Run the
`claude` commands from the project you want to work on:

```sh
git clone https://github.com/ricccec/codewright.git ~/codewright

claude --plugin-dir ~/codewright --agent codewright:arch
claude --plugin-dir ~/codewright --agent codewright:refactor
```

## Install

```sh
claude plugin marketplace add ricccec/codewright
claude plugin install codewright@codewright
```

Then start a session with one of the two leads, from the project you want to work on:

```sh
# Feature development
claude --agent codewright:arch

# Codebase refactoring
claude --agent codewright:refactor
```

## What codewright adds to your repository

On its first run in a repository, the lead proposes a setup, one part at a time. Nothing is written
until you agree, and a part you decline is recorded as declined.

| Path | Purpose |
|---|---|
| `.claude/codewright.json` | The project config: where the artifacts live, the test command, the checker command. |
| `docs/codewright/` | The master plan, the decision register, the status page, the milestone history, and the milestone plans, reports and reviews. |
| Your test suites | Fitness tests of the design, a size budget and architecture tests, added when you approve them. |
| `.claude/settings.local.json` | Optional: the Concise output style and the 1-hour prompt cache for this repository's sessions. |

```mermaid
flowchart-elk TD
    A[".claude/"]
    A --> B["codewright.json"]
    A --> L["settings.local.json"]

    C["docs/codewright/"]
    C --> D["Master plan"]
    C --> E["Decision register"]
    C --> F["Status page"]
    C --> G["Milestone plans, reports and reviews"]

    I["Your test suites"]
    I --> J["Size budget"]
    I --> K["Architecture tests"]
```

A few things setup settles with you:

- **Existing artifacts.** If the repository already keeps a decision register or a status page,
  codewright uses those rather than starting new ones. If it uses `doc/` instead of `docs/`, the
  artifacts go under `doc/codewright/`.
- **Committed or local.** Setup asks whether codewright's files are committed with the project and
  checks your `.gitignore` against the answer. The milestone plans, reports and reviews are
  throwaway: that folder is never committed unless you ask for it.
- **Commits.** Setup asks whether the lead may commit the work it approves, and the lead asks again
  once per session. It never pushes, and the other agents never commit.

## Uninstall

```sh
claude plugin uninstall codewright@codewright
claude plugin marketplace remove codewright
```

Uninstalling the plugin leaves the project config and the artifacts in place. Delete
`.claude/codewright.json` and the artifacts folder to remove them.

If something looks off, see [Troubleshooting](troubleshooting.md).
