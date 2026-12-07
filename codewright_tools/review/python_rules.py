import ast

from codewright_tools.review.changes import ChangedFile
from codewright_tools.review.findings import RuleResult, Verdict, summarize_rule
from codewright_tools.review.python_source import (
    INIT_MODULE,
    is_source_path,
    list_function_definitions,
    list_unused_imports,
    parse_python_source,
)
from codewright_tools.review.review_input import ReviewInput

SECTION_EXPRESSIONS = "General rules"
SECTION_FUNCTIONS = "Functions"
BARE_VERBS: frozenset[str] = frozenset(
    {"process", "handle", "run", "discover", "execute", "perform", "manage", "do", "helper"}
)
PRINT_FUNCTION = "print"


def list_python_files(review: ReviewInput) -> list[ChangedFile]:
    return [changed for changed in review.changed_files if changed.is_python]


def list_added_print_lines(changed: ChangedFile) -> list[int]:
    tree: ast.Module | None = parse_python_source(changed.after_source)
    if tree is None:
        return []
    return sorted(
        node.lineno
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == PRINT_FUNCTION
        and node.lineno in changed.added_lines
    )


def check_no_added_print(review: ReviewInput) -> RuleResult:
    source_files: list[ChangedFile] = [c for c in list_python_files(review) if is_source_path(c.path)]
    offending: list[str] = [f"{c.path}:{line}" for c in source_files for line in list_added_print_lines(c)]
    return summarize_rule("A1", SECTION_EXPRESSIONS, Verdict.FAIL, offending, len(source_files), "source files")


def list_new_unused_imports(changed: ChangedFile) -> list[str]:
    before: set[str] = list_unused_imports(changed.before_source)
    after: set[str] = list_unused_imports(changed.after_source)
    return sorted(after - before)


def check_no_new_unused_imports(review: ReviewInput) -> RuleResult:
    checkable: list[ChangedFile] = [c for c in list_python_files(review) if not c.path.endswith(INIT_MODULE)]
    offending: list[str] = [f"{c.path}: {name}" for c in checkable for name in list_new_unused_imports(c)]
    return summarize_rule("A3", SECTION_EXPRESSIONS, Verdict.FAIL, offending, len(checkable), "python files")


def list_new_bare_verb_functions(changed: ChangedFile) -> list[str]:
    before_tree: ast.Module | None = parse_python_source(changed.before_source)
    after_tree: ast.Module | None = parse_python_source(changed.after_source)
    if after_tree is None:
        return []
    known: set[str] = set() if before_tree is None else set(list_function_definitions(before_tree))
    introduced: dict[str, int] = {
        name: line for name, line in list_function_definitions(after_tree).items() if name not in known
    }
    return [f"{changed.path}:{line} {name}" for name, line in introduced.items() if is_bare_verb(name)]


def is_bare_verb(qualified_name: str) -> bool:
    return qualified_name.rsplit(".", 1)[-1].lstrip("_") in BARE_VERBS


def check_no_bare_verb_functions(review: ReviewInput) -> RuleResult:
    python_files: list[ChangedFile] = list_python_files(review)
    offending: list[str] = [item for changed in python_files for item in list_new_bare_verb_functions(changed)]
    return summarize_rule("A6", SECTION_FUNCTIONS, Verdict.FAIL, offending, len(python_files), "python files")
