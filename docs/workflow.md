# The codewright workflow

codewright treats software development as a sequence of small, independently reviewable units of
work. A lead agent works out a plan with you, hands each piece to a specialised agent, reviews what
comes back, and asks you whenever a decision is yours to make. Think of it as a small development
team following an established engineering process.

```mermaid
flowchart-elk TD
    U(["You"])
    A["Architect"]
    P[("Master plan, decision register, status page")]
    G["Groundworker"]
    T["Test writer"]
    B["Coder"]
    V["Second-pass reviewer"]
    C[("Codebase")]

    U <--> A
    A <--> P
    A --> G
    A --> T
    A --> B
    A --> V
    G --> C
    T --> C
    B --> C
    A -.->|reviews| C
    V -.->|reviews| C
```

The *architect* is the only agent you talk to. It keeps the master plan, records each decision you
take in the decision register, and keeps the status page current, so a later session can pick up
where this one stopped.

## Milestones and changes

The master plan is a list of **milestones**. Each milestone is split into **changes**, each small
enough for one commit. Every change goes through the same cycle:

```mermaid
flowchart-elk TD
    A["1. PLAN"]
    B["2. PREPARE"]
    C["3. TEST"]
    D["4. BUILD"]
    E["5. REVIEW"]
    F{"Approved?"}
    G["FIX"]
    H["COMMIT"]

    A --> B --> C --> D --> E --> F
    F -->|No| G --> E
    F -->|Yes| H
```

1. **Plan:** once per milestone, the *architect* hands the milestone to a *coder*, which breaks it
   into changes and writes their implementation plan. The *architect* reviews and approves it.
2. **Prepare:** once per milestone, before its first change, the *groundworker* plans and then
   makes the moves that will make the milestone's changes easy, without changing behavior. The *architect* reviews the plan before any code moves.

Steps 3 to 6 repeat for each change of the milestone.

3. **Test:** the *test writer* writes tests for the behaviour the plan states. They must initially
   fail. The *architect* checks that each one fails for the right reason.
4. **Build:** a fresh *coder* agent implements the functionality until the tests pass.
5. **Review:** the *architect* checks the result itself. It runs the tests and the checker, plants
   deliberate bugs to see the tests catch them and goes through the project's rules one by one. This
   is the full review of the change, its tests included.
6. **Approve:** the *architect* commits the change, only after approving it. The other agents never
   commit, and nobody pushes.

Every stage ends with a review. The *architect* fixes small things itself, such as a name or the
wording of a comment. Any other work that doesn't pass goes back to the agent that did it with the
findings, **up to two fix rounds; after that, what is still open comes to you.**

### The first session

The first time codewright runs in a repository, it proposes a setup before any other work: the
project config, how codewright's rules fit with the project's own, a baseline review of the code,
the fitness tests, an optional smoke run and notification. See the [installation
guide](installation.md) for what it adds to your repository.

### Seeing a design in code before it's built

When a plan creates something other code will call, such as a library, a plugin interface or an HTTP
API, or data that is stored or shared, such as a database schema or a file format, the *architect*
offers to write a **design document** with you first. It shows the design in code: how it is used,
its names, signatures and fields, and the hard cases. Nothing that builds it
starts until you approve it, and each milestone updates the parts it builds. You can also ask for one
with `/codewright:design-doc`.

### Profiles
Not every milestone needs every stage. Each milestone of the master plan names a profile:

| Profile | For | Stages |
|---|---|---|
| `feature` | new behaviour, contract changes | plan, prepare, tests, build |
| `fix` | a bug with a known cause | plan, tests that reproduce the bug, build |
| `mechanical` | renames, moves, translations: no behaviour change | plan, build |
| `refactor` | resolving the smells a refactoring plan lists | plan, tests that pin today's behaviour, refactor |

A milestone without a profile is a `feature` milestone. A `feature` or `refactor` review also gets a
second pass from a reviewer with a fresh context, which sees the change but not the architect's
findings.

### Where the time goes

When a milestone closes, the lead checks what it and the roles spent the time on. If test suites,
mutation testing or another kind of command took more than a third of it, the milestone's report says
so and suggests one change to your project. You decide.

To check at any other time, run `/codewright:profiler`.

The lead also adds a line to the milestone history, `history.jsonl` beside the status page: time, tokens, fix rounds,
commits, what the reviews found and a few notes. Claude Code deletes old transcripts, so this is what
remains of them. It's committed only if you chose to commit *codewright*'s artifacts.

### Milestones side by side

Milestones run one after the other unless `max_streams` in `.claude/codewright.json` allows more.
Then the lead may run independent milestones at the same time: two subprojects of a monorepo, a
frontend and a backend whose contract is already settled, or two modules of one application that
share no file. The lead offers to turn this on when a master plan has two such milestones. Each gets a **stream**: a git worktree
and a branch of its own, limited to the paths the master plan says it touches. The cycle inside a
stream is the same.

A finished milestone lands on your branch by itself: the lead rebases it, runs the suites on the
combined code if your branch had moved, and fast-forwards only if they pass. If two milestones turn
out to conflict, nothing lands and the lead comes to you. Streams don't work yet for projects that
span several repositories.

## The two leads

```mermaid
flowchart-elk TD
    C(["codewright"])

    C --> A["Architect"]
    C --> R["Refactoring lead"]

    A --> A1["Feature planning"]
    A --> A2["Multi-agent development"]
    A --> A3["Architectural oversight"]

    R --> R1["Codebase assessment"]
    R --> R2["Refactoring plan"]
    R --> R3["Incremental improvements"]
    R --> R4["Behavior preservation"]
```

### Architect

```sh
claude --agent codewright:arch
```

Tell the architect what you want to build. It works out the master plan with you, one milestone at a
time, delegates the planning and the implementation of each milestone, and keeps you informed of
progress. You can also ask it to resume existing work: it reads the status page and tells you where
things stand.

### Refactoring lead

```sh
claude --agent codewright:refactor
```

Tell the refactoring lead which part of the codebase you want to improve. It agrees the scope with
you and proposes how many scouts to send. The scouts survey the code for smells, a merger turns
their reports into one survey, and the lead checks their findings and builds a refactoring plan from
it with you. Bugs the survey finds are fixed first, as `fix` milestones. Each refactoring milestone
then pins today's behaviour with tests before any code moves, so it changes structure and nothing
else.

> codewright is designed for complex development tasks, not every coding session. Its workflow adds
> agents, reviews, tests and coordination, and that costs time and tokens.
