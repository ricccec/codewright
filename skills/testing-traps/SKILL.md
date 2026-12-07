---
name: testing-traps
description: Ways a test or a check goes green without proving anything, each with how to avoid it - state set by hand, path-scanning tests after a move, imports measured in one process, local config, mutants that fail for the wrong reason. Preloaded into the roles that write or move tested code.
user-invocable: false
---

# Testing traps

Each of these produced a green result that proved nothing. Check for them before you report.

- **Drive the path that sets state.** A test that sets a field by hand (`turn.status = DONE`) pins
  the code that reads it, not the code that writes it. For each state a behaviour depends on, at
  least one test reaches it through the real write.
- **A move can blind a path-scanning test.** Some tests check every file under a folder (`rglob`,
  `iterdir`, a glob over `src/`). After you move code, find the tests that scan paths, and prove
  each still covers the moved code with a mutant there that the test kills. A test that silently
  covers less still passes.
- **One process per import measurement.** To see what importing a module does (side effects, what it
  pulls in), import it in a fresh interpreter, one module per process. In a process where it is
  already loaded, a second import shows nothing, and a submodule runs its package's `__init__`
  first.
- **Run the baseline without local config.** Run a new test once in a clean checkout without the
  ignored local files (`.env`, local settings). A test that passes only because of your machine's
  configuration is green for the wrong reason.
- **A mutant must fail for its reason.** Read each killed mutant's failure. One that kills the run
  with an import error, a crash or a 500 proves nothing about the assertion the test was written
  for; replace it with a mutant the assertion catches.
- **Run the current code on the red input.** Before you claim a red test fails on its assertion, run
  today's code on its input. A new argument or a new shape often raises a `TypeError` first, and a
  test that cannot reach its assertion is not red, it is broken.
- **Prove a removed field has no caller left.** A search misses dynamic access. After removing a
  field, make the model reject unknown fields in a scratch copy (Pydantic: `extra="forbid"`) and run
  the suites: any caller still passing it fails.
