# Group 6 — Control flow and dependencies

- **S53 Inappropriate Static Dependencies** (Martin) — Components rely on concrete implementations or global static functionality when they should depend on abstractions. This makes substitution, testing and independent evolution harder.
- **S54 Prefer Polymorphism to Conditionals** (Martin) — Large conditional structures repeatedly select behavior based on an object's type. Polymorphism can move those decisions into the relevant implementations and simplify the calling code.
- **S55 Encapsulate Conditionals** (Martin) — Complex boolean expressions are embedded directly in control flow. Giving them meaningful names makes their purpose easier to understand and reduces duplication.
- **S56 Negative Conditionals** (Martin) — Conditions expressed primarily through negation make branches harder to reason about. Positive conditions generally communicate intent more directly.
- **S57 Nested Conditionals** (Martin) — Deeply nested branches make execution paths difficult to follow. Guard clauses and early returns can flatten the structure.
- **S58 Unclear Logical Dependencies** (Martin) — One operation depends on another, but the dependency is not explicitly represented in the design. Make the relationship visible rather than relying on assumptions.
- **S59 Misleading Conventions** (Martin) — Code relies on naming or structural conventions that are not enforced or made explicit. Important dependencies and relationships should be represented in the actual structure of the program.
- **S60 Unclear Algorithm** (Martin) — An implementation is difficult to understand because its algorithm is unnecessarily complicated or poorly expressed. Developers should be able to explain why it works, not merely trust that it does.
- **S61 Unnecessary Indirection** (Martin) — Code introduces additional layers of delegation or abstraction without providing meaningful separation or flexibility. The resulting navigation cost outweighs the benefits.
- **S62 Inconsistent Standards** (Martin) — Different parts of the codebase follow different conventions without a good reason. Consistency reduces the amount of local knowledge required to work on unfamiliar code.
