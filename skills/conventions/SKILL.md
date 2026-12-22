---
name: conventions
description: "Default code conventions of the staged build: expressions, functions, file size, folders, comments and Python typing. Preloaded into every role. A project's own CLAUDE.md adds to these and wins where it differs."
user-invocable: false
---

# Code conventions

These are the defaults. The project's own `CLAUDE.md` and rule files add to them and win where they
differ, unless a decision in the register settles that conflict otherwise. The lead reviews
every diff against them, rule by rule.

## Expressions

- **One statement does one thing.** A statement that both constructs a domain value and consumes it
  hides the construction. Bind the constructed value to a name, and annotate that name with its
  type, so a wrong shape is reported against the construction, where the mistake is and where the
  expected type is written, rather than against an argument position, where the reader can only
  recover the shape from the callee's signature.
- **Bind when the value has a name in the type system**, or when the call already carries other
  weight (`await`, a walrus, 3+ arguments). A bare options dict stays inline: `parse(text,
  strict=True)` is fine.
- **Line count is not a metric.** Never collapse statements to shorten a diff.

## Functions

- **The name is the documentation.** If a function needs a comment above its signature to say what
  it does, the name is wrong. Fix the name; don't add the comment.
- **Long and meaningful beats short and puzzling.** Brevity is worth something, but never the
  semantics a reader needs. Drop a word only if the name still answers the same question without it.
- **Avoid articles in a name, and words that add nothing.** `the`, `a` and `an` carry no meaning:
  `prune_conversation_in_background`, not `prune_the_conversation_in_the_background`. Test names are
  sentences and are exempt.
- **Name a function with a verb and its object.** A name starts with its verb, never an article, and
  most of the time ends on its object or qualifier. The test: reading the name alone, can someone
  answer *what does this return or change?* A bare verb (`process`, `handle`, `run`, `discover`)
  names a category, not a result. When the object is the whole module (`mount`, `build`), the object
  is implied, not missing.
- **One abstraction level per function.** Every line answers the same kind of question. Smells: more
  than 2-3 levels of nested blocks, or a body over ~30 LOC. Hard ceiling ~50 LOC.
- **Validate at system boundaries only**: user input, external APIs, file formats, webhook payloads.
  Trust internal code and framework guarantees. No defensive checks inside private functions or
  between layers we control.
- **Name every magic value.** A record length, a bank number, an opcode, a sentinel: each encodes a
  protocol decision. A fact needs a name to be checkable.

## File size

Size is a proxy for responsibility count, and responsibility count is what is actually measured. One
file holds one or two responsibilities, in practice around **~150 LOC**.

- **Over 250 LOC is a smell, not a violation.** Read it as a prompt to look for responsibilities
  that got stuffed in together.
- **Exempt:** tests, and generated or tabular data files. Also tooling that serves the work
  rather than the product (a migration script, a split manifest, a one-off measuring tool), once
  the user has named it as such: never exempt a file on your own judgement.

## Folders

A folder is an **address**: it answers *"what kind of things are here?"*. A file that defines a
domain entity carries that entity's name and answers *"what is this?"*.

Reach for the domain name first, but an architectural name (`shared/`, `core/`, `services/`,
`adapters/`) is sometimes the honest one. Two failure modes, and the second is the common one:

1. Using an architectural noun when a plain domain name was sitting there.
2. **Inventing a domain name to avoid an architectural one.** A name that means nothing to someone
   who knows the domain but not this codebase's private choices is jargon, and worse than `core/`.

**Aim for ~5-6 files per folder, and no more than ~10.** Resolve small-files-versus-small-folders by
nesting, under two conditions:

1. **Each level answers a different question.** Three levels of the same question reads as
   indecision; domain, then concern-within-it, is two questions.
2. **Every level earns its name.** If a folder can't be named without repeating its parent or
   reaching for a filler word (`misc`, `common`, `utils`, `helpers`), flatten it or re-cut the
   boundary.

**Depth: ~5 levels below `src/` is fine; 6 starts to look suspicious.** Prefer a wider folder over
another level.

## Comments

A code file should explain itself. If the code needs prose, it needs better function and variable
names, one fewer responsibility, or functions at a single abstraction level. Refactoring beats
commenting. A header comment states intent plus anything genuinely non-obvious or contestable.

- **A comment must never name the file's consumers.** Explain the code by what it does and what it
  depends on, never by who calls it. Naming a caller asserts a dependency from provider to consumer
  that the imports do not have, and the comment rots as soon as that caller changes.
- **Don't preamble a fix with the story of the bug.** History goes in the commit body. The code
  should read as though it had always been right.
- **No workflow references in the code.** No decision ID of the register, and no milestone, change
  number or plan name, in a comment, a test name, a marker's reason or an assertion message: say the
  rule in words. The register and the plans are working files, and their IDs mean nothing to a
  reader of the code.
- **One narrow exception:** prose recording a **measurement or a falsification**, a fact that cost
  work to find and that the code cannot show, may stay. It licenses that fact alone, not a changelog
  entry at every fix site, and not naming a consumer.

## Python

Applies to every `.py` file.

- **Bind and annotate.** Bind the constructed value and annotate the binding. If a callee returns
  the wrong shape, the inline form reports it against the consumer's parameter; the bound form
  reports it against the assignment, the place the mistake was made and the expected shape written.
- **Least visible by default.** A name starts private (`_name`) and becomes public only when code
  outside its module uses it. Being public is a promise of callers elsewhere; never make something
  public "in case it's needed".
- **Types are documentation.** Annotate every parameter and every return. Use the most specific
  type that is true: a domain type beats a primitive, and a primitive beats nothing (`MapId` over
  `str`, `Literal["a", "b"]` over `str`, a `TypedDict` or dataclass over `dict[str, Any]`).
- **Name what a container holds.** A key or an element that stands for a domain concept gets a
  domain type (`CustomerId = NewType("CustomerId", str)`). An annotation never nests three
  containers: name the inner ones with a type alias that says what they hold
  (`OrdersByCustomer = dict[CustomerId, list[Order]]`), so `dict[Region, OrdersByCustomer]` says
  what `dict[str, dict[str, list[Order]]]` hides.
- **Type an injected dependency as its interface** (a `Protocol` or an ABC), not as a concrete class
  or `Any`.
- **Declare the interface on the implementation.** Subclass the `Protocol` or ABC explicitly, even
  where structural typing would accept the class without it, so a reader of the class sees the role
  it plays.
- **Bytecode.** Prefix test and tool invocations with `PYTHONDONTWRITEBYTECODE=1`. A stale `.pyc`
  can fake a passing result with matching size and mtime.
