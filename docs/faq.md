# Frequently asked questions

**Getting started**

1. [What is *codewright*?](#what-is-codewright)
2. [Is it hard to get started? What happens the first time I launch it?](#is-it-hard-to-get-started-what-happens-the-first-time-i-launch-it)
3. [Do I have to adapt my project to *codewright*, or does it adapt to me?](#do-i-have-to-adapt-my-project-to-codewright-or-does-it-adapt-to-me)
4. [Should I use it for a one-off bugfix or a small feature?](#should-i-use-it-for-a-one-off-bugfix-or-a-small-feature)
5. [How is it different from just asking Claude to build something?](#how-is-it-different-from-just-asking-claude-to-build-something)

**Fitting your project**

6. [Does it work on an existing codebase, or only on new projects?](#does-it-work-on-an-existing-codebase-or-only-on-new-projects)
7. [Which languages does it support?](#which-languages-does-it-support)
8. [I already use my own decisions files or planning docs. Will it use them?](#i-already-use-my-own-decisions-files-or-planning-docs-will-it-use-them)
9. [Can I use it with my favourite skills and MCP servers?](#can-i-use-it-with-my-favourite-skills-and-mcp-servers)
10. [Can I use my own coding conventions and CLAUDE.md?](#can-i-use-my-own-coding-conventions-and-claudemd)
11. [Does it work with a non-standard Claude Code setup?](#does-it-work-with-a-non-standard-claude-code-setup)

**Launching and files**

12. [Can I launch it with a slash command?](#can-i-launch-it-with-a-slash-command)
13. [Should I commit *codewright*'s files?](#should-i-commit-codewrights-files)

**How the workflow runs**

14. [What are profiles, and how do I pick one?](#what-are-profiles-and-how-do-i-pick-one)
15. [Why does every change need red tests before any code is written?](#why-does-every-change-need-red-tests-before-any-code-is-written)
16. [What does the groundworker do, and why is it separate from the coder?](#what-does-the-groundworker-do-and-why-is-it-separate-from-the-coder)
17. [Why doesn't the architect edit production code itself?](#why-doesnt-the-architect-edit-production-code-itself)
18. [Does it ever stop and ask me, or does it just carry on?](#does-it-ever-stop-and-ask-me-or-does-it-just-carry-on)
19. [Can I stop in the middle of a milestone and resume tomorrow?](#can-i-stop-in-the-middle-of-a-milestone-and-resume-tomorrow)
20. [How do I pause this thing?!](#how-do-i-pause-this-thing)
21. [How do I see where things stand?](#how-do-i-see-where-things-stand)
22. [I have an idea that doesn't fit the current plan. What should I do?](#i-have-an-idea-that-doesnt-fit-the-current-plan-what-should-i-do)

**Cost and speed**

23. [Which models does it use?](#which-models-does-it-use)
24. [How many tokens does a typical milestone cost?](#how-many-tokens-does-a-typical-milestone-cost)
25. [Can I make it faster (and cheaper)?](#can-i-make-it-faster-and-cheaper)

**Customising the rules**

26. [Can I add my own smells to the refactoring survey?](#can-i-add-my-own-smells-to-the-refactoring-survey)
27. [Can I turn off a checker rule, or use my own linter instead?](#can-i-turn-off-a-checker-rule-or-use-my-own-linter-instead)

# Getting started

### What is *codewright*?

A Claude Code plugin: a bundle of custom skills, hooks and scripts. It runs your project the way a small, disciplined team would. You talk to a
lead agent: the *architect* for new work, the *refactoring lead* for cleaning up existing code. See [the
workflow](workflow.md) for the full picture and [the manifesto](manifesto.md) for why.

### Is it hard to get started? What happens the first time I launch it?

Just start a session with `claude --agent codewright:arch` from inside your repository,
and say what you want to build.

The first time it runs, *codewright* looks around without touching any of your files. It learns about your conventions and workflow, and guides you one step at a time to set things up. You're free to tell it what you'd rather do your way, and *codewright* helps you settle each conflict between its rules and yours. It also proposes a baseline review of the code.

Nothing is written until you agree. See
[what it adds to your repository](installation.md#what-codewright-adds-to-your-repository).

### Do I have to adapt my project to *codewright*, or does it adapt to me?

It adapts to you. It learns your rules and asks you which
side wins wherever its conventions and yours disagree. Your answers are recorded as decisions, so later
sessions follow them too.

### Should I use it for a one-off bugfix or a small feature?

No. *Codewright* is intended for long builds across many sessions on large codebases. Every change goes through planning, tests and review, and
that costs time and tokens. Use it when a mistake would be expensive.

### How is it different from just asking Claude to build something?

Plain Claude Code writes the code and tells you when the job is done. But *correctness* is just one metric to evaluate well-crafted software. *Codewright* uses a structured approach aimed at keeping your codebase maintainable and clean, no matter how many features you build. Its [workflow](workflow.md) is rooted in well-established [best practices in software engineering](manifesto.md), which matter as much as ever in the age of coding agents.

# Fitting your project

### Does it work on an existing codebase, or only on new projects?

Both. Upon first launch inside a codebase, *codewright* performs a baseline review of the existing code and conventions. A dedicated lead, the [refactoring lead](workflow.md#refactoring-lead) (`codewright:refactor`), is built specifically for codebases that already exist and need some polishing: it surveys your code
for smells, fixes existing bugs, and pins today's behaviour with tests before moving anything, so any further work starts on a solid foundation.

### Which languages does it support?

Any language, but with an asterisk. One of the tools *codewright* uses is a *conformance checker*, a script that enforces our [conventions](../skills/conventions/SKILL.md). The checker reads only Python code, so if you're not using Python *codewright* relies only on the agents' reviews, which is fine in most situations. During setup, the lead also offers to chain your own linter after the checker. See [Requirements](installation.md#requirements).

### I already use my own decisions files or planning docs. Will it use them?

Yes. *Codewright* studies your repo before touching anything and proposing its own conventions, and uses what it finds.

### Can I use it with my favourite skills and MCP servers?

Your skills stay available in your own conversation with the lead agent. The sub-agents that do the
work - which you don't interact with directly - use only *codewright*'s own skills. If a skill of yours encodes
a rule, put the rule in a rule file instead (see the next question).

The same goes for MCP servers: the lead can use them, the sub-agents can't. They start with only the
file, search and shell tools they need, because every extra tool or skill is read again at every turn. If the
work needs something from an MCP server, tell the lead, which can put it in the plan.

### Can I use my own coding conventions and CLAUDE.md?

Yes. Your `CLAUDE.md` and any other rule files you list under `paths.rule_files` in
`.claude/codewright.json` are read in full by every agent and every review, on top of *codewright*'s
own conventions. Where the two disagree, *codewright* asks you to pick one; the answer goes in the decision register, which wins over
every rule file.

### Does it work with a non-standard Claude Code setup?

It has been used with a separate configuration directory (`CLAUDE_CONFIG_DIR`) behind a corporate
proxy. Two things to know there: the plugin must be installed in that configuration, or loaded with
`--plugin-dir` on every launch, resume included; and anything the plugin's scripts need, such as
`python3`, must be on the `PATH` of that environment. Other setups, such as Bedrock or Vertex, have
not been tried yet.

# Launching and files

### Can I launch it with a slash command?

Nope, you need to use `--agent codewright:arch` or `codewright:refactor`. The lead has to be the main agent of the session, because it spawns the other agents and only the
main agent can do that. `--agent` makes the lead the session itself, with its own instructions and
model from the first message. A slash command would only add instructions to an ordinary session.

### Should I commit *codewright*'s files?

Your choice: *codewright* asks, and checks your `.gitignore` against your answer. *Codewright*'s main artifacts (the config, the master
plan, the decision register and the status page) are worth committing if others work on the
project. The milestone plans, reports and reviews are throwaway and are never committed unless you
ask. See [what *codewright* adds to your
repository](installation.md#what-codewright-adds-to-your-repository) for the full list.

# How the workflow runs

### What are profiles, and how do I pick one?

*Codewright* workflows are built around five stages: plan, prepare, tests, build and review. A profile says which stages a milestone runs and which are left out. The lead proposes
one profile for each milestone when you write the master plan together. The available profiles are `feature` (the most thorough, for new behaviour), `fix` (for a bug with a
known cause), `mechanical` (for renames and moves) and `refactor` (for resolving smells). See [Profiles](workflow.md#profiles).

### Why does every change need red tests before any code is written?

A test written after the code tends to check what the code does rather than what it should do. A
test that fails first, and passes only once the change is in, proves the change did what the plan
said. *Codewright* also plants bugs in the new code to check the tests catch them.

### What does the groundworker do, and why is it separate from the coder?

Before a feature is built, the groundworker reshapes the existing code so the feature is easy to
add, without changing behaviour: "make the change easy, then make the easy change".

### Why doesn't the architect edit production code itself?

Because a reviewer who wrote the change can't judge it with fresh eyes, and a
lead agent that's busy writing code loses track of the plan. The architect (and the refactoring lead) only plans, reviews and decides; the agents it
spawns write the code and the tests.

### Does it ever stop and ask me, or does it just carry on?

It carries on through everything it can approve itself, but sometimes might stop to get your decision onto something critical. Specifically, expect *codewright* to stop for you when:

- a stage still fails after two fix rounds;
- a decision is needed that the register and the project's docs don't answer;
- it would edit the register or a `CLAUDE.md`, install something or push;
- it and an agent disagree on a finding;
- a check needs a human, a run would call a paid service, or the plan is done.

### Can I stop in the middle of a milestone and resume tomorrow?

Yes. *Codewright* keeps the status page current after every stage. Start a new session the same way,
with `claude --agent codewright:arch`, and just ask
to resume: it reads the status page and picks up where the work stopped.
If an agent is still working, [pause it first](#how-do-i-pause-this-thing).

### How do I pause this thing?!

Run `/codewright:pause`. The lead starts nothing new, waits for the running agent to hand its work
back, records where to pick up and tells you when it's safe to close.

Can't wait? `/codewright:pause now` stops the agent too. Its unfinished files stay in place, and you
decide what to do with them when you're back.

If closing the session doesn't end it, see
[Troubleshooting](troubleshooting.md#the-session-is-still-running-after-i-closed-it).

### How do I see where things stand?

Run `/codewright:status`. It reports the current milestone out of the total, each change's stage,
what is done, what is ahead and what waits on you.

### I have an idea that doesn't fit the current plan. What should I do?

Run `/codewright:backlog <the idea>`, or just tell the lead agent. It records the idea in the project's
backlog and carries on with the current work. Open entries come back to you when the next master
plan is written, and at the end of the current one - so no new idea is ever lost.

# Cost and speed

### Which models does it use?

The two leads run on Opus: they plan, review and decide, which is where judgment matters most. The
agents that write code and tests, and the scouts that read it, run on Sonnet, which does that work
well at a fraction of the cost. A `mechanical` milestone runs its workers on Haiku.

### How many tokens does a typical milestone cost?

It depends mostly on the size of the codebase, since every agent reads the code it works on. Here are some estimations, based on real projects:

| Codebase | Tokens per milestone |
|---|---|
| A small app, around 15,000 lines | 5–10M |
| A mid-size project | about 50M |
| A large multi-repository backend | 90–150M |

More than 90% of those tokens are cache reads, which cost a fraction of fresh input; fresh input, cache
writes and output together come to 0.4–8M per milestone. Expect about a third of the tokens to run on Opus,
half on Sonnet and the rest on Haiku. Beware that a long build on a large codebase can use a significant share
of your weekly budget: see [Can I make it faster?](#can-i-make-it-faster-and-cheaper)

### Can I make it faster (and cheaper)?

Yes, you can!

- Open the master plan and mark milestones that change no behaviour as `mechanical`: two stages, on Haiku.
- Keep milestones small, so each review has less to read.
- Use `/compact` when the lead's context grows, rather than letting every turn re-read it. *Codewright* might remind you to do it from time to time.
- Run the smoke test less often, with `smoke_every` in `.claude/codewright.json`.
- For a refactoring's initial survey, ask the lead agent to use a narrower scope or spawn fewer scout agents.

# Customising the rules

### Can I add my own smells to the refactoring survey?

Not yet. The refactoring survey checks a fixed catalogue of [88 smells](../skills/smells/SKILL.md). However, there's a workaround. If you load *codewright* from
a local checkout, you can edit our smells or add your own to the group files in `skills/smells/groups/`. Don't renumber or remove the existing ones: the refactoring lead cites them by number. Keep in mind that the edit applies to every
project and an update of the plugin replaces it.

### Can I turn off a checker rule, or use my own linter instead?

Yes, both. In `.claude/codewright.json`, list a rule's ID under `checker_disable` and the checker
reports it as not applicable; setup does this for you when one of your rules wins over one of
*codewright*'s. The `checker` key is a command, so you can chain your own linter after
`codewright-check`; keep `codewright-check` in it, since it also checks the commit messages.
