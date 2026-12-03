# Group 7 — Comments and documentation

- **S63 Inappropriate Information in Comments** (Martin) — Comments contain information better maintained elsewhere, such as authorship, change history or issue references. Source control and project-management systems are better suited to that information.
- **S64 Obsolete Comments** (Martin) — Comments no longer accurately describe the implementation. They mislead readers and can be worse than having no comments at all.
- **S65 Redundant Comments** (Martin) — Comments simply repeat what the code already makes obvious. They add noise and create another thing that must be maintained.
- **S66 Poorly Written Comments** (Martin) — Comments are vague, inaccurate, unnecessarily verbose or poorly expressed. If a comment is necessary, it should communicate useful information clearly.
- **S67 Commented-Out Code** (Martin) — Disabled code is left in the source instead of being removed. It creates clutter and uncertainty; version control already preserves previous implementations.
- **S68 Comments as a Substitute for Clear Code** (Fowler, Martin) — Comments explain code that is unnecessarily complicated or poorly named. Rather than documenting the confusion, improve the implementation so its intent is apparent.
