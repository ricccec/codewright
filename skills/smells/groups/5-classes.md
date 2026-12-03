# Group 5 — Class design and responsibilities

- **S35 Large Class** (Fowler) — A class accumulates too many fields, methods or responsibilities. It becomes difficult to understand and is likely to change for unrelated reasons.
- **S36 Divergent Change** (Fowler) — A single class is frequently modified for different, unrelated reasons. This indicates that it contains responsibilities that should probably be separated.
- **S37 Shotgun Surgery** (Fowler) — A single change requires small modifications across many different classes or modules. Related behavior is scattered instead of being organized around a coherent responsibility.
- **S38 Feature Envy** (Fowler, Martin) — A method uses more data and functionality from another class than from its own class. Its responsibility may belong closer to the data it manipulates.
- **S39 Middle Man** (Fowler) — A class delegates most of its behavior to another class without adding meaningful value. The unnecessary intermediary complicates navigation and communication.
- **S40 Message Chains / Transitive Navigation** (Fowler, Martin) — Code navigates through a sequence of objects to reach an internal detail, creating dependencies on intermediate structures. Changes to those structures can break distant clients.
- **S41 Inappropriate Intimacy** (Fowler) — Two classes depend excessively on each other's internal implementation details. They become difficult to change independently.
- **S42 Insider Trading** (Fowler) — Modules exchange too much internal information or rely on each other's implementation details. This creates unnecessary coupling and weakens encapsulation.
- **S43 Artificial Coupling** (Martin) — Two components are connected even though no genuine conceptual or functional dependency exists. Their relationship unnecessarily restricts independent development and modification.
- **S44 Misplaced Responsibility** (Martin) — Functionality lives in a class or module that does not naturally own it. This makes the design harder to understand and often creates unnecessary dependencies.
- **S45 Base Classes Depending on Their Derivatives** (Martin) — A base class knows about or depends on its subclasses. This reverses the expected dependency direction and makes the inheritance hierarchy harder to extend.
- **S46 Refused Bequest** (Fowler) — A subclass inherits behavior or data that it does not need or actively rejects. This suggests that the inheritance relationship does not accurately represent the underlying domain.
- **S47 Alternative Classes with Different Interfaces** (Fowler) — Two classes perform essentially the same role but expose different interfaces. Their inconsistency makes them harder to substitute or use interchangeably.
- **S48 Parallel Inheritance Hierarchies** (Fowler, first edition) — Creating a subclass in one hierarchy consistently requires creating a corresponding subclass in another. This introduces a maintenance dependency between otherwise separate class structures.
- **S49 Inappropriate Static** (Martin) — Functionality is implemented as static when it would benefit from polymorphism, substitution or instance-specific behavior. Static methods can unnecessarily constrain testing and extension.
- **S50 Code at the Wrong Level of Abstraction** (Martin) — Different abstraction levels are mixed within the same class or module. This makes the design harder to understand and often indicates that responsibilities should be separated.
- **S51 Multiple Languages in One Source File** (Martin) — A source file mixes different languages or syntaxes, such as application code, SQL, HTML and scripting. This increases cognitive overhead and complicates tooling and maintenance.
- **S52 Incomplete Library Class** (Fowler, first edition) — A third-party library lacks functionality that your application needs, leading to repeated workarounds or duplicated extensions. This is a limitation of a dependency rather than necessarily a defect in your own design.
