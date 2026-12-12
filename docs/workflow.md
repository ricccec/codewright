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

## Steps and groups

The master plan is a list of **steps**. Each step is split into **groups**, each one a change small
enough for one commit. Every group goes through the same cycle:

```mermaid
flowchart-elk TD
    A["1. PLAN<br/>Define the step's groups and acceptance criteria"]
    B["2. PREPARE<br/Refactor without changing behavior"]
    C["3. TEST<br/>Write failing tests"]
    D["4. BUILD<br/>Implement the functionality until the tests pass"]
    E["5. REVIEW<br/>Independent verification"]
    F{"Approved?"}
    G["FIX<br/>Address review findings"]
    H["COMMIT<br/>Accept the changes"]

    A --> B --> C --> D --> E --> F
    F -->|No| G --> E
    F -->|Yes| H
```

1. **Plan:** once per step, the *architect* hands the step to a *coder*, which breaks it into groups
   and writes their implementation plan. The *architect* reviews and approves it.
2. **Prepare:** the *groundworker* reshapes the existing code to make the upcoming change easier, without changing behavior.
3. **Test:** the *test writer* writes tests for the behaviour the plan states. They must initially fail.
4. **Build:** a fresh *coder* agent implements the functionality until the tests pass.
5. **Review:** the *architect* checks the result itself. It runs the tests and the checker, plants deliberate bugs to see the tests catch them and goes through the
   project's rules one by one.
6. **Approve:** commit the changes only after explicit architectural approval.

Every stage ends with a review. Work that doesn't pass goes back to the coding agent with the
findings, **up to two fix rounds; after that, what is still open comes to you.**

### The first session

The first time codewright runs in a repository, it proposes a setup before any other work: the project
config, how codewright's rules fit with the project's own, a baseline review of the code, the
fitness tests, an optional smoke run and notification. See the
[installation guide](installation.md) for what it adds to your repository.

### Profiles
Not every step needs every stage. Each step of the master plan names a profile:

| Profile | For | Stages |
|---|---|---|
| `feature` | new behaviour, contract changes | plan, prepare, tests, build |
| `fix` | a bug with a known cause | plan, tests that reproduce the bug, build |
| `mechanical` | renames, moves, translations: no behaviour change | plan, build |
| `refactor` | resolving the smells a refactoring plan lists | plan, tests that pin today's behaviour, refactor |

A step without a profile is a `feature` step. A `feature` or `refactor` review also gets a second
pass from a reviewer with a fresh context, which sees the change but not the architect's findings.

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

Tell the architect what you want to build. It works out the master plan with you, one step at a
time, delegates the planning and the implementation of each step, and keeps you informed of
progress. You can also ask it to resume existing work: it reads the status page and tells you where
things stand.

### Refactoring lead

```sh
claude --agent codewright:refactor
```

Tell the refactoring lead which part of the codebase you want to improve. It agrees the scope with
you and proposes how many scouts to send. The scouts survey the code for smells, a merger turns
their reports into one survey, and the lead checks their findings and builds a refactoring plan
from it with you. Bugs the survey finds are fixed first, as `fix` steps. Each refactoring step then
pins today's behaviour with tests before any code moves, so it changes structure and nothing else.

> codewright is designed for complex development tasks, not every coding session. Its workflow adds
> agents, reviews, tests and coordination, and that costs time and tokens.
