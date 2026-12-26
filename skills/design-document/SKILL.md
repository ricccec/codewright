---
name: design-document
description: Write with the user, and keep true, a design document that shows a public API or another interface in code instead of prose - how callers use it, its names and signatures, and its hard cases - approved before anyone builds it. Use when a master plan creates or reshapes something other code calls (a library, a plugin interface, an HTTP API, a seam between modules), or when the user asks to see a design in code.
argument-hint: "<the interface to design>"
---

# The design document

It shows an interface in code, with little prose, so the user judges what callers will write and
read before it exists. It is the spec of that interface: the master plan says in which order it is
built, the decision register why it is so. The register wins if they disagree.

Only a lead writes it, with the user. An interface small enough for one question needs no document:
show it in the question, as `lead-conduct` says.

## Where it is

`paths.design` in `.claude/codewright.json`. If the config has no such key, look for a design
document the project already keeps and propose it; otherwise propose `design.md` in the folder of
`paths.master_plan`. Add the key once the user agrees.

## What it holds

In this order, leaving out what the interface has no use for:

1. **Words.** A short table of the terms the interface uses, each with an example.
2. **In use.** What a caller writes for the most common task, from start to result, on a real example
   of the project. For an HTTP API, a request and its response.
3. **The interface.** Its public names, types and signatures, the errors a caller can get, and a
   sentence only where the code cannot say it.
4. **The hard cases.** The real inputs most likely to break the design, each worked through in code.
   Take them from the project, and ask the user which they would try first.

Write names as the `conventions` skill and the project's rule files want them: the user reads them
here first, and the roles copy them. Leave out private helpers and the bodies of functions, unless
the body is itself what is being decided. A section nobody needs to call the interface, or to judge
it, does not belong here.

The first line of each code block is a comment that tags it:

- `planned`: approved or proposed, and not built yet;
- `built: <file or module>::<name>`: shows a definition that exists, without its private parts.

## Agree on it

Draft section 2 first and show it alone: when the way it is used is wrong, the rest is wasted. Then
write the others, and ask the user to read the file. Take open choices one question at a time, record
in the register the decisions that come out of it, and correct the document. No milestone that builds
the interface starts before the user says the document is approved; record that date on the status
page. Other milestones can go on.

## Keep it true

- Each milestone of the master plan that builds part of the interface names the document's sections
  it builds. Its "Done when" includes that their blocks read `built` and match the code.
- Name the document and those sections in the spawn prompts of that milestone, and tell each role to
  read only them. The coder updates their blocks in the change that builds them, in the same commit.
- A role that finds the approved design wrong or impossible sends `HOLD`. A changed public name,
  signature or behaviour needs the user's yes: show the before and after in code, then record the
  decision, correct the document and amend the milestone plan.
- In the review of such a change, compare each `built` block with its definition, and each public name
  the change adds with the document. A difference, or a public name the document does not show, is a
  finding.
- A project can check the `built` blocks with a test of its own. Propose one when the language makes
  it cheap, comparing public names and signatures only: a test that compares bodies fails on
  refactorings the callers cannot see.
