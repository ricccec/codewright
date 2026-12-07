import re
from collections.abc import Callable

from codewright_tools.review.commits import Commit
from codewright_tools.review.findings import RuleResult, Verdict, summarize_rule
from codewright_tools.review.review_input import ReviewInput

SECTION = "Commits"
MAX_SUBJECT_LENGTH = 99
SUBJECT_SHAPE: re.Pattern[str] = re.compile(r"^(?P<type>[a-z]+)\((?P<scope>[^)]+)\): (?P<text>\S.*)$")
PLAN_SCOPE: re.Pattern[str] = re.compile(r"\b(step|phase|plan)(\b|\d)|\b\d+[a-z]\b", re.IGNORECASE)
PLAN_REFERENCES: tuple[re.Pattern[str], ...] = (
    re.compile(r"\bsteps?\s+\d", re.IGNORECASE),
    re.compile(r"\bphase\s+\d", re.IGNORECASE),
    re.compile(r"\bwork item \d", re.IGNORECASE),
    re.compile(r"\bGroup [A-Z]\b"),
)
TRAILER_LINE: re.Pattern[str] = re.compile(r"^[A-Za-z][\w-]*: \S")
TRAILER_MARKERS: tuple[str, ...] = ("co-authored-by", "signed-off-by", "generated with")
NON_IMPERATIVE_ENDINGS: tuple[str, ...] = ("ed", "ing", "s")
IMPERATIVE_DESPITE_ENDING: frozenset[str] = frozenset(
    {"access", "address", "bring", "bypass", "embed", "exceed", "feed", "focus", "need", "pass", "proceed", "seed", "speed", "succeed"}
)
SUBJECT_TEXT_SEPARATOR = ": "

ProblemFinder = Callable[[Commit], str | None]


def check_each_commit(rule_id: str, severity: Verdict, review: ReviewInput, find_problem: ProblemFinder) -> RuleResult:
    problems: list[str] = []
    for commit in review.commits:
        problem: str | None = find_problem(commit)
        if problem:
            problems.append(f"{commit.short_sha} {problem}")
    return summarize_rule(rule_id, SECTION, severity, problems, len(review.commits), "commits")


def find_overlong_subject(commit: Commit) -> str | None:
    if len(commit.subject) > MAX_SUBJECT_LENGTH:
        return f"subject is {len(commit.subject)} characters"
    return None


def find_bad_subject_shape(commit: Commit) -> str | None:
    shape: re.Match[str] | None = SUBJECT_SHAPE.match(commit.subject)
    if not shape:
        return "subject is not type(scope): text"
    if PLAN_SCOPE.search(shape.group("scope")):
        return f"scope '{shape.group('scope')}' names a plan step or phase"
    return None


def find_non_imperative_verb(commit: Commit) -> str | None:
    text: str = commit.subject.partition(SUBJECT_TEXT_SEPARATOR)[2] or commit.subject
    words: list[str] = text.lower().split()
    first_word: str = words[0] if words else ""
    if first_word in IMPERATIVE_DESPITE_ENDING:
        return None
    if first_word.endswith(NON_IMPERATIVE_ENDINGS) and not first_word.endswith("ss"):
        return f"'{first_word}' is not imperative"
    return None


def find_missing_body(commit: Commit) -> str | None:
    return None if commit.body_paragraphs else "has no body"


def find_trailer(commit: Commit) -> str | None:
    lowered: str = commit.message.lower()
    for marker in TRAILER_MARKERS:
        if marker in lowered:
            return f"carries '{marker}'"
    if not commit.body_paragraphs:
        return None
    last_paragraph_lines: list[str] = commit.body_paragraphs[-1].splitlines()
    if all(TRAILER_LINE.match(line) for line in last_paragraph_lines):
        return f"final paragraph is a trailer block: '{last_paragraph_lines[0]}'"
    return None


def find_plan_reference(commit: Commit) -> str | None:
    for pattern in PLAN_REFERENCES:
        found: re.Match[str] | None = pattern.search(commit.message)
        if found:
            return f"refers to a plan: '{found.group(0)}'"
    return None


def check_subject_length(review: ReviewInput) -> RuleResult:
    return check_each_commit("C1", Verdict.FAIL, review, find_overlong_subject)


def check_subject_shape(review: ReviewInput) -> RuleResult:
    return check_each_commit("C2", Verdict.FAIL, review, find_bad_subject_shape)


def check_imperative_mood(review: ReviewInput) -> RuleResult:
    return check_each_commit("C3", Verdict.WARN, review, find_non_imperative_verb)


def check_body_present(review: ReviewInput) -> RuleResult:
    return check_each_commit("C4", Verdict.WARN, review, find_missing_body)


def check_no_trailers(review: ReviewInput) -> RuleResult:
    return check_each_commit("C5", Verdict.FAIL, review, find_trailer)


def check_no_plan_references(review: ReviewInput) -> RuleResult:
    return check_each_commit("C6", Verdict.FAIL, review, find_plan_reference)
