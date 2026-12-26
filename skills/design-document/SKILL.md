---
name: design-document
description: Write with the user, and keep true, a design document that shows an interface or a data structure in code instead of prose - how it is used, its names, signatures and fields, and its hard cases - approved before anyone builds it. Use when a master plan creates or reshapes something other code calls (a library, a plugin interface, an HTTP API, a seam between modules) or data that is stored, exchanged or shared across modules (a database schema, a file format, a central data model), or when the user asks to see a design in code.
argument-hint: "<the interface or data structure to design>"
---

# The design document

It shows an interface or a data structure in code, with little prose, so the user judges what callers
will write and what the data will look like before either exists. It is the spec of what it shows: the
master plan says in which order it is built, the decision register why it is so. The register wins if
they disagree.

Only a lead writes it, with the user. Something small enough for one question needs no document: show
it in the question, as `lead-conduct` says. A structure used inside a single module needs none either.

## Where it is

`paths.design` in `.claude/codewright.json`. If the config has no such key, look for a design
document the project already keeps and propose it; otherwise propose `design.md` in the folder of
`paths.master_plan`. Add the key once the user agrees.

## What it holds

In this order, leaving out what the subject has no use for:

1. **Words.** A short table of the terms it uses, each with an example.
2. **In use.** What a caller writes for the most common task, from start to result, on a real example
   of the project. For an HTTP API, a request and its response. For data,
   a record filled in as the project would, with no secret or personal data copied from a real one, and
   the main reads and writes.
3. **The definition.** Its public names, types and signatures, the errors a caller can get, and a
   sentence only where the code cannot say it. For data, the definition in the project's own form (SQL,
   a model class, a JSON example), with its types, keys, constraints and relations.
4. **The hard cases.** The real inputs most likely to break the design, each worked through in code.
   Take them from the project, and ask the user which they would try first. For data, also the invalid
   states it must refuse, and what happens to the records that exist today.

Write names as the `conventions` skill and the project's rule files want them: the user reads them
here first, and the roles copy them. Leave out private helpers and the bodies of functions, unless
the body is itself what is being decided. A section nobody needs to use the design, or to
judge it, does not belong here.

The first line of each code block is a comment that tags it; where the language has no
comments, such as JSON, the tag goes on the line above the block:

- `planned`: approved or proposed, and not built yet;
- `built: <file or module>::<name>`: shows a definition that exists, without its private parts.

## Agree on it

Draft section 2 first and show it alone: when the way it is used is wrong, the rest is wasted. Then
write the others, and ask the user to read the file. Take open choices one question at a time, record
in the register the decisions that come out of it, and correct the document. While the user reads, keep to short answers, as `lead-conduct` says: what a
type means or why a field exists takes a sentence or an example, not a review of the design. After a
correction, name what changed and where in a line or two; the user reads the rest in the file. No milestone that builds
it starts before the user says the document is approved; record that date on the status
page. Other milestones can go on.

## Keep it true

- Each milestone of the master plan that builds part of the design names the document's sections
  it builds. Its "Done when" includes that their blocks read `built` and match the code.
- Name the document and those sections in the spawn prompts of that milestone, and tell each role to
  read only them. The coder updates their blocks in the change that builds them, in the same commit.
- A role that finds the approved design wrong or impossible sends `HOLD`. A changed public name,
  signature, behaviour, field, type or constraint needs the user's yes: show the before and after in code, then record the
  decision, correct the document and amend the milestone plan.
- In the review of such a change, compare each `built` block with its definition, and each public name
  or stored field the change adds with the document. A difference, or a name the document does not show, is a
  finding.
- A project can check the `built` blocks with a test of its own. Propose one when the language makes
  it cheap, comparing public names, signatures and fields only: a test that compares bodies fails on
  refactorings the callers cannot see.
