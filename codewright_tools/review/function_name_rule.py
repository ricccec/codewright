import ast

from codewright_tools.review.changes import ChangedFile
from codewright_tools.review.findings import RuleResult, Verdict, summarize_rule
from codewright_tools.review.python_source import is_contract_case_path, is_test_path, list_function_definitions, parse_python_source
from codewright_tools.review.review_input import ReviewInput

SECTION = "Functions"
RULE_ID = "A6b"
ARTICLES: frozenset[str] = frozenset({"the", "a", "an"})
DANGLING_PREPOSITIONS: frozenset[str] = frozenset({"of", "in", "on", "to", "for", "from", "with", "by"})
WORD_SEPARATOR = "_"


def read_function_words(qualified_name: str) -> list[str]:
    own_name: str = qualified_name.rsplit(".", 1)[-1]
    return [word for word in own_name.lower().split(WORD_SEPARATOR) if word]


def find_naming_fault(qualified_name: str) -> str | None:
    words: list[str] = read_function_words(qualified_name)
    articles: list[str] = [word for word in words if word in ARTICLES]
    if articles:
        return f"article '{articles[0]}'"
    if words and words[-1] in DANGLING_PREPOSITIONS:
        return f"ends on the preposition '{words[-1]}'"
    return None


def list_new_function_names(changed: ChangedFile) -> dict[str, int]:
    before_tree: ast.Module | None = parse_python_source(changed.before_source)
    after_tree: ast.Module | None = parse_python_source(changed.after_source)
    if after_tree is None:
        return {}
    known: set[str] = set() if before_tree is None else set(list_function_definitions(before_tree))
    return {name: line for name, line in list_function_definitions(after_tree).items() if name not in known}


def list_new_misnamed_functions(changed: ChangedFile) -> list[str]:
    offending: list[str] = []
    for name, line in list_new_function_names(changed).items():
        fault: str | None = find_naming_fault(name)
        if fault is not None:
            offending.append(f"{changed.path}:{line} {name} ({fault})")
    return offending


def check_no_misnamed_functions(review: ReviewInput) -> RuleResult:
    named_files: list[ChangedFile] = [c for c in review.changed_files if c.is_python and not is_test_path(c.path) and not is_contract_case_path(c.path)]
    offending: list[str] = [item for changed in named_files for item in list_new_misnamed_functions(changed)]
    return summarize_rule(RULE_ID, SECTION, Verdict.FAIL, offending, len(named_files), "non-test python files")
