# Group 4 — Data and state management

- **S26 Global Data** (Fowler) — Data can be accessed or modified from anywhere in the system, making it difficult to determine where changes originate. Encapsulation and controlled access reduce this risk.
- **S27 Mutable Data** (Fowler) — Data can change unexpectedly, creating hidden dependencies between different parts of the program. Limiting mutation makes behavior more predictable.
- **S28 Primitive Obsession** (Fowler) — Primitive types are used to represent concepts that deserve dedicated abstractions, such as money, dates, identifiers or measurements. Domain-specific types can enforce invariants and make invalid states harder to represent.
- **S29 Data Clumps** (Fowler) — The same groups of fields or parameters repeatedly appear together in different places. They probably represent a meaningful concept that deserves its own object or structure.
- **S30 Temporary Field** (Fowler) — An object's field is only meaningful or populated under certain circumstances. This creates confusion because the object's valid state depends on the execution context.
- **S31 Data Class** (Fowler) — A class contains data but little or no meaningful behavior, leaving other classes responsible for manipulating its internal state. Consider moving relevant behavior closer to the data it operates on.
- **S32 Too Much Information** (Martin) — A class or module exposes more data, methods or implementation details than its clients need. Excessive information increases coupling and makes changes more difficult.
- **S33 Overridden Safeties** (Martin) — Code disables or bypasses safeguards, such as compiler warnings, static analysis rules or failing tests, to make a problem disappear. This hides potentially serious defects rather than addressing them.
- **S34 Incorrect Boundary Conditions** (Martin) — Code behaves incorrectly at edge cases, such as empty collections, zero values, maximum limits or off-by-one boundaries. These cases need explicit handling and testing.
