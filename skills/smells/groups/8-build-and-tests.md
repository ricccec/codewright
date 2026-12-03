# Group 8 — Build, environment and testing

These concern the repository as a whole, not one portion of it: one scout covers this group for the
whole scope.

- **S69 Build Requires More Than One Step** (Martin) — Building the project requires several manual operations instead of a simple, repeatable command. This creates friction and increases the risk of inconsistent builds.
- **S70 Tests Require More Than One Step** (Martin) — Running tests requires complicated manual preparation or multiple commands. Testing should be easy enough that developers can run it frequently.
- **S71 Insufficient Tests** (Martin) — Important functionality, execution paths or failure conditions are not covered by automated tests. Missing tests allow regressions to pass unnoticed.
- **S72 Ignoring Test Coverage** (Martin) — Developers do not use coverage information to identify untested areas. Coverage is not proof of correctness, but it can reveal gaps in the test suite.
- **S73 Skipping Trivial Tests** (Martin) — Simple behavior is left untested because it appears too obvious to fail. Trivial code can still contain mistakes, especially when assumptions change.
- **S74 Ignored Tests** (Martin) — Tests are disabled or skipped without understanding why they fail or what behavior is ambiguous. Ignoring them can hide defects or unresolved design questions.
- **S75 Insufficient Boundary Testing** (Martin) — Tests focus on normal inputs and overlook edge conditions. Bugs frequently emerge at the boundaries of valid input ranges.
- **S76 Insufficient Regression Testing Around Bugs** (Martin) — When a bug is discovered, nearby cases are not tested thoroughly. This misses related defects and allows similar failures to recur.
- **S77 Failure Patterns Not Investigated** (Martin) — Repeated test failures are treated as isolated incidents instead of being analyzed for common causes. Patterns often reveal deeper design or implementation problems.
- **S78 Ignoring Coverage Patterns** (Martin) — Developers fail to investigate why certain areas consistently lack coverage. The distribution of untested code can reveal architectural weaknesses or neglected responsibilities.
- **S79 Slow Tests** (Martin) — Tests take so long that developers avoid running them frequently. Slow feedback discourages continuous testing and delays the discovery of defects.
