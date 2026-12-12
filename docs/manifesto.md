# The ideas behind codewright

AI coding tools dramatically lower the cost of producing code. But generating code and producing
working, maintainable software are two very different things.

Kent Beck describes this as **Features vs. Futures**. Every project starts with zero features and a
virtually unlimited number of possible futures: things you could build, change, or experiment with.
Every feature you add consumes some of those possibilities. Constraints accumulate, changes become
harder, and eventually implementing a new feature means breaking something else. *You've run out of
futures.* And what used to take a team of developers years can now be done by a swarm of coding
agents in a few days.

The answer isn't to stop building features. It's to alternate between expanding the system with new
functionality and consolidating its design to preserve future flexibility: don't just keep adding
features, make room for the next ones.

## Two ingredients

To embrace AI-assisted development without abandoning engineering discipline, two things are
needed:

- A
  [**philosophy of software design**](https://web.stanford.edu/~ouster/cgi-bin/aposd2ndEdExtract.pdf)
  that acts as a guiding principle: an understanding of what good code
  [looks like](../skills/conventions/SKILL.md), what bad code
  [smells like](../skills/smells/SKILL.md), and how to keep a codebase maintainable.
- A [**structured development workflow**](workflow.md), designed to tackle complex applications and
  large codebases without letting software entropy take over.

## The philosophy

More code should not automatically mean more complexity, more technical debt, or less control over
the system.

codewright draws inspiration from a few established software engineering principles. These aren't
new ideas, but in the age of AI slop and vibe coding, they're more necessary than ever.

### Clean Code

Here's a simple, irrefutable fact of life: code is read far more often than it's written. Old code
is read for [fun](https://github.com/munificent/vigil),
[learning](https://fabiensanglard.net/second_reality/) and fixing bugs. And before you can write
*new* code, you need to read (and understand) the code you're building on top of.

A sound [aesthetic of code](https://www.oreilly.com/library/view/clean-code-a/9780136083238/) should
therefore serve primarily the people who will have to understand, modify, and maintain it later.
Meaningful names, clearly communicated intent, focused responsibilities, well-designed
abstractions, and manageable complexity matter.

> codewright treats readability and maintainability as engineering concerns rather than cosmetic
> preferences.

### Refactoring

[Refactoring](https://martinfowler.com/books/refactoring.html) is a bit like stretching: it's the
thing you should do before the thing you want to do.

In the short term, stretching might seem pointless and annoying. A waste of time that's keeping you
from the actual workout. But you know the truth: stretching is what helps you keep exercising, day
after day, without breaking yourself.

So stretch before you exercise, and refactor before you implement a new feature.

> codewright treats refactoring as an integral part of the software development cycle, not
> something to postpone until the codebase becomes unmanageable. Every new feature starts with a
> round of refactoring.

### Test-Driven Development

Tests aren't just a safety net added after implementation. They're an explicit part of the
development process and a means of communicating intent: they define what the implementation
should do before the implementation is built.

They're also what gives us the confidence to refactor and change existing code without introducing
regressions.

> codewright [puts tests ahead of implementation](https://www.amazon.com/dp/0321146530). The job
> isn't done until all tests are green.

## Design goals

codewright is opinionated by design. Its conventions aim to enforce a few fundamental properties:

- **Incremental development:** Prefer small, understandable changes over massive implementation
  sessions.
- **Behavior preservation:** Refactoring must not silently introduce functional changes.
- **Test-driven development:** New functionality must be backed by tests before implementation.
- **Independent verification:** Never assume that an agent's claim is sufficient evidence.
- **Preserving optionality:** Keep the codebase easy to change and extend as requirements evolve.
- **Explicit approval:** Nothing is considered complete until reviewed.
- **Traceability:** Maintain a record of decisions, progress, and outstanding work.
- **Human oversight:** Keep the user in control of important decisions and unresolved
  disagreements.

## Limitations and trade-offs

codewright is designed for complex development tasks, not necessarily for every coding session. Its
workflow introduces additional agents, reviews, tests, and coordination overhead. This costs tokens
and time.

It's intended for situations where the cost of introducing architectural problems, regressions, or
unmanageable complexity outweighs the overhead of a more disciplined process. For a typo, a
one-line bug fix, or a small isolated change, this is probably overkill.

> And, of course, the workflow is only as good as the requirements, tests, and architectural guidance
> it receives. **Human judgment remains essential.**
