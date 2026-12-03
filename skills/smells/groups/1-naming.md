# Group 1 — Naming and readability

- **S1 Mysterious Name** (Fowler) — Names of variables, functions or classes fail to communicate their purpose. Readers must investigate the implementation to understand what something represents.
- **S2 Names Should Be Descriptive** (Martin) — Names should reveal intent, avoid ambiguity and communicate the role of the thing they identify. Prefer established terminology and meaningful distinctions over abbreviations or vague names.
- **S3 Names at the Wrong Level of Abstraction** (Martin) — Names should reflect the level at which an abstraction operates. A high-level concept should not have a name that describes low-level implementation details.
- **S4 Inconsistent Naming** (Martin) — Similar concepts are named differently, or the same word is used for different concepts. This forces readers to learn unnecessary variations and makes the code harder to navigate.
- **S5 Gratuitous Encodings** (Martin) — Names contain unnecessary prefixes, type information or other encoded metadata. Such conventions add noise and can become misleading when the underlying implementation changes.
- **S6 Names That Hide Side Effects** (Martin) — A function's name suggests a simple operation, but calling it also modifies state or performs additional actions. Its name should communicate its actual behavior.
- **S7 Obscured Intent** (Martin) — Code expresses what it does in a way that hides why it does it. Readers must reconstruct the programmer's reasoning instead of understanding the intent directly.
