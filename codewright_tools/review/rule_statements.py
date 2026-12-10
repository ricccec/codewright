"""One sentence per rule, shown next to its ID so a reader can act on a finding without the code."""

RULE_STATEMENTS: dict[str, str] = {
    "C1": "the subject is under 100 characters",
    "C2": "the subject reads type(scope): description, with a scope that is not a step or a phase; type: description where no single module fits",
    "C3": "the subject is in the imperative mood",
    "C4": "a body explains why",
    "C6": "no step, phase, group or work-item reference, and no decision ID of the register, in the message",
    "A1": "no print() added to source code",
    "A2": "no commented-out code",
    "A3": "no new unused import",
    "A4": "no comment names the code's consumers",
    "A5": "no comment tells the story of a bug",
    "A6": "no function named with a bare verb: name the verb and its object",
    "A6b": "no article in a function name, and no name that ends on a preposition",
    "A7": "in tests, no call to the project's code nested in another call's arguments: bind it first",
    "A7b": "no exception built inside another call or a keyword: bind it first",
    "A7c": "a binding of a call to the project's code is annotated with its type",
    "A8a": "no secret or credential file added",
    "A8b": "no new file in the repository root",
    "A8c": "no new documentation file outside docs/ and the config's paths",
    "A9": "a file holds one or two responsibilities, around 150 lines",
    "A9b": "no test function over 50 lines",
}
