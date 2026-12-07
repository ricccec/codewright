import ast
from typing import NamedTuple

from codewright_tools.review.changes import ChangedFile
from codewright_tools.review.findings import RuleResult, Verdict, summarize_rule
from codewright_tools.review.python_source import is_test_path, parse_python_source
from codewright_tools.review.review_input import ReviewInput

SECTION = "Functions"
RULE_ID = "A9b"
FUNCTION_LINE_LIMIT = 50


class FunctionSpan(NamedTuple):
    line: int
    size: int


NO_SPAN: FunctionSpan = FunctionSpan(line=0, size=0)


def list_function_spans(tree: ast.AST, prefix: str = "") -> dict[str, FunctionSpan]:
    found: dict[str, FunctionSpan] = {}
    for child in ast.iter_child_nodes(tree):
        if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
            qualified: str = prefix + child.name
            last_line: int = child.end_lineno or child.lineno
            found[qualified] = FunctionSpan(child.lineno, last_line - child.lineno + 1)
            found.update(list_function_spans(child, qualified + "."))
        elif isinstance(child, ast.ClassDef):
            found.update(list_function_spans(child, prefix + child.name + "."))
        else:
            found.update(list_function_spans(child, prefix))
    return found


def read_function_spans(source: str) -> dict[str, FunctionSpan]:
    tree: ast.Module | None = parse_python_source(source)
    return {} if tree is None else list_function_spans(tree)


def list_grown_oversized_functions(changed: ChangedFile) -> list[str]:
    before: dict[str, FunctionSpan] = read_function_spans(changed.before_source)
    after: dict[str, FunctionSpan] = read_function_spans(changed.after_source)
    return [
        f"{changed.path}:{span.line} {name} ({span.size} lines)"
        for name, span in after.items()
        if span.size > FUNCTION_LINE_LIMIT and span.size > before.get(name, NO_SPAN).size
    ]


def check_no_oversized_test_functions(review: ReviewInput) -> RuleResult:
    test_files: list[ChangedFile] = [c for c in review.changed_files if c.is_python and is_test_path(c.path)]
    offending: list[str] = [item for changed in test_files for item in list_grown_oversized_functions(changed)]
    return summarize_rule(RULE_ID, SECTION, Verdict.WARN, offending, len(test_files), "test files")
