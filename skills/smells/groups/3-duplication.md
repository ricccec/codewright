# Group 3 — Duplication and unnecessary complexity

- **S18 Duplicated Code** (Fowler, Martin) — The same or substantially similar logic appears in multiple places. Changes must be replicated consistently, increasing maintenance costs and the risk of divergent behavior.
- **S19 Repeated Switches** (Fowler) — The same conditional logic based on a type or discriminator appears in multiple locations. Adding a new type requires modifying several places, suggesting that polymorphism or another abstraction may be more appropriate.
- **S20 Loops** (Fowler) — Traditional loops can obscure the transformation being performed on a collection. Where appropriate, pipelines using operations such as map, filter and reduce express the intent more clearly.
- **S21 Magic Numbers** (Martin) — Numeric or literal values appear without explanation of their meaning. Named constants make their purpose explicit and centralize changes.
- **S22 Dead Code** (Martin) — Code is unreachable, obsolete or no longer contributes to the system. It increases the amount of code developers must understand and maintain without providing value.
- **S23 Clutter** (Martin) — Unnecessary imports, empty constructors, redundant declarations and other irrelevant elements distract from the actual logic. Remove anything that does not contribute meaningfully.
- **S24 Speculative Generality** (Fowler) — Abstractions, extension points or flexibility are introduced for hypothetical future requirements. They complicate the current design without providing present value.
- **S25 Lazy Element** (Fowler) — A class, function or other abstraction does so little that its existence is not justified. Its responsibilities could be absorbed by another element without losing clarity.
