# Group 2 — Functions and methods

- **S8 Long Function** (Fowler) — A function contains too many operations or responsibilities, making it difficult to understand and modify. Smaller functions with meaningful names make the logic easier to follow.
- **S9 Too Many Arguments / Long Parameter List** (Fowler, Martin) — A function requires too many parameters, making calls difficult to understand and increasing the chance of incorrect argument combinations. Consider grouping related parameters into an object or redesigning the interface.
- **S10 Output Arguments** (Martin) — Arguments are used to return information by modifying objects passed into a function. This violates the usual expectation that arguments are inputs and makes the function's effects harder to understand.
- **S11 Flag Arguments** (Martin) — A boolean parameter determines which of several behaviors a function performs. This often indicates that the function should be split into separate, more explicit operations.
- **S12 Selector Arguments** (Martin) — An argument selects which behavior a function should execute, effectively turning it into a collection of different functions. Separate functions or polymorphism often provide a clearer interface.
- **S13 Dead Function** (Martin) — A function is never called or contributes nothing to the program. Keeping unused functionality increases maintenance costs and creates uncertainty about whether it is still needed.
- **S14 Functions That Do More Than One Thing** (Martin) — A function handles multiple independent responsibilities, making it harder to understand, test and reuse. Each function should represent one coherent operation.
- **S15 Multiple Levels of Abstraction in One Function** (Martin) — A function mixes high-level business operations with low-level implementation details. Readers must constantly switch mental contexts to understand what is happening.
- **S16 Hidden Temporal Coupling** (Martin) — Operations must be executed in a particular order, but that dependency is not expressed explicitly. Calling them in the wrong sequence can produce incorrect behavior.
- **S17 Arbitrary Function Structure** (Martin) — Functions are organized without a meaningful logical progression, forcing readers to jump between unrelated operations. Their structure should reflect the underlying problem.
