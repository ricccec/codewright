import ast
import builtins

from codewright_tools.review.changes import ChangedFile
from codewright_tools.review.findings import RuleResult, Verdict, summarize_rule
from codewright_tools.review.python_source import read_bound_import_name, is_test_path, parse_python_source
from codewright_tools.review.review_input import ReviewInput

SECTION = "Expressions"
RULE_ID = "A7"
BUILTIN_NAMES: frozenset[str] = frozenset(dir(builtins))
TEST_DOUBLE_ROOTS: frozenset[str] = frozenset(
    {"pytest", "mock", "unittest", "patch", "Mock", "MagicMock", "AsyncMock", "PropertyMock", "NonCallableMock", "call", "ANY", "sentinel"}
)
IGNORED_ROOTS: frozenset[str] = BUILTIN_NAMES | TEST_DOUBLE_ROOTS
MAX_LOCATIONS_SHOWN = 10


def find_callee_root(call: ast.Call) -> str | None:
    node: ast.expr = call.func
    while isinstance(node, ast.Attribute):
        node = node.value
    return node.id if isinstance(node, ast.Name) else None


def list_module_callable_names(tree: ast.Module) -> set[str]:
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.add(node.name)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            names.update(read_bound_import_name(alias) for alias in node.names)
    return names - IGNORED_ROOTS


def list_argument_values(call: ast.Call) -> list[ast.expr]:
    values: list[ast.expr] = [arg.value if isinstance(arg, ast.Starred) else arg for arg in call.args]
    return values + [keyword.value for keyword in call.keywords]


def has_nested_user_call(call: ast.Call, user_names: set[str]) -> bool:
    outer_root: str | None = find_callee_root(call)
    if outer_root is None or outer_root in IGNORED_ROOTS:
        return False
    nested: list[ast.Call] = [value for value in list_argument_values(call) if isinstance(value, ast.Call)]
    return any(find_callee_root(inner) in user_names for inner in nested)


def list_nested_call_lines(changed: ChangedFile) -> list[int]:
    tree: ast.Module | None = parse_python_source(changed.after_source)
    if tree is None:
        return []
    user_names: set[str] = list_module_callable_names(tree)
    return sorted(
        node.lineno
        for node in ast.walk(tree)
        if isinstance(node, ast.Call) and node.lineno in changed.added_lines and has_nested_user_call(node, user_names)
    )


def describe_file_findings(path: str, lines: list[int]) -> str:
    shown: str = ", ".join(str(line) for line in lines[:MAX_LOCATIONS_SHOWN])
    return f"{path}: {len(lines)} nested calls, first lines {shown}"


def check_no_nested_calls_in_tests(review: ReviewInput) -> RuleResult:
    test_files: list[ChangedFile] = [c for c in review.changed_files if c.is_python and is_test_path(c.path)]
    lines_by_path: dict[str, list[int]] = {c.path: list_nested_call_lines(c) for c in test_files}
    offending: list[str] = [describe_file_findings(path, lines) for path, lines in lines_by_path.items() if lines]
    return summarize_rule(RULE_ID, SECTION, Verdict.WARN, offending, len(test_files), "test files")
