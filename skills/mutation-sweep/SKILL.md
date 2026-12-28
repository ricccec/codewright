---
name: mutation-sweep
description: How to break code on purpose and see which test notices, with codewright-mutate - the spec file, running mutants in parallel, giving each only the tests meant to kill it, and reading the result. Preloaded into the leads and the roles that write or move tested code.
user-invocable: false
---

# Mutation sweep

To break code on purpose, always run `codewright-mutate <spec.json>`. Do not write a script of your
own that applies mutants, and never break the shared tree by hand. The tool copies the working tree
to scratch folders, checks that the tests pass in each copy, runs several mutants at the same time,
and leaves the real tree alone.

Write the spec outside the repository, and run the tool from the root of the repository that holds
the mutated files:

```json
{
  "workdir": ".",
  "command": ["/abs/path/.venv/bin/python", "-m", "pytest", "-q", "tests/test_cart.py"],
  "timeout_seconds": 120,
  "mutants": [
    {"name": "total ignores quantity", "file": "src/cart.py", "old": "price * quantity", "new": "price"},
    {"name": "discount applied twice",
     "command": ["/abs/path/.venv/bin/python", "-m", "pytest", "-q", "tests/test_discount.py"],
     "edits": [
       {"file": "src/cart.py", "old": "return total", "new": "return discount(total)"},
       {"file": "src/order.py", "old": "cart.total()", "new": "discount(cart.total())"}
     ]}
  ]
}
```

- `workdir` is relative to the repository root. An absolute path is refused, since it would run the
  tests on the real tree.
- `command` is a list of words. The copies hold no ignored file, so name an interpreter in `.venv`
  by its absolute path. For anything a shell does, use `["sh", "-c", "..."]`.
- `old` occurs exactly once in its file. A mutant that changes several places lists them in `edits`.
- `jobs`, optional, is how many mutants run at once: half the machine's cores by default. Set it to
  1 when the tests share something outside their folder and `TMPDIR`, such as a port or a database.

## Keep it fast

- **Run only the tests meant to kill the mutant**, not the suites: name their file or their cases in
  `command`, and give a mutant its own `command` when other tests should catch it. A narrow command
  also proves that the intended test noticed, not another one. In a compiled project, the command
  builds first and then runs only those cases. If the project has no way to run part of its tests,
  run the suites and say so in your report, so that the lead can propose one. Use few different
  commands: each also runs once, in every copy, on the unbroken code.
- **When a mutant survives a narrow command**, the test you meant does not bite. Fix the test, or
  run that one mutant against the suites if you expected another test to catch it.
- **Put all the mutants of a sweep in one spec**, so that the copies are made and built once. After
  a fix, run again only the mutants whose code or tests changed.

## Read the result

The table gives each mutant's outcome and the last lines of its output. The full output of every run
is in the folder the last line names, next to the spec.

- **A killed mutant must fail for its reason.** Read its failure: it must be the assertion the test
  was written for. An import error, a compile error, a crash or a 500 proves nothing; replace that
  mutant with one the assertion catches.
- **A mutant that timed out** counts as held only if the change can make the code hang. Otherwise
  raise `timeout_seconds` or lower `jobs`, and run it again.
- **An invalid mutant** was never applied: correct its `old`.

The tool copies only the repository it runs in. When tests load the mutated file from a sibling
repository's install, they see the real one and every mutant survives: point the command at the copy
instead, for example with `["env", "PYTHONPATH=src", ...]`.
