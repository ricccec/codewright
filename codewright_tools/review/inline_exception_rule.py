import ast
import builtins

from codewright_tools.review.changes import ChangedFile
from codewright_tools.review.findings import RuleResult, Verdict, summarize_rule
from codewright_tools.review.python_source import parse_python_source
from codewright_tools.review.review_input import ReviewInput

SECTION = "Expressions"
RULE_ID = "A7b"
EXCEPTION_NAME_SUFFIXES: tuple[str, ...] = ("Error", "Exception")
CONTAINER_TYPES: tuple[type[ast.expr], ...] = (ast.List, ast.Tuple, ast.Set)
MAX_LOCATIONS_SHOWN = 10


def find_callee_name(call: ast.Call) -> str | None:
    if isinstance(call.func, ast.Name):
        return call.func.id
    if isinstance(call.func, ast.Attribute):
        return call.func.attr
    return None


def is_builtin_exception_name(name: str) -> bool:
    candidate: object = getattr(builtins, name, None)
    return isinstance(candidate, type) and issubclass(candidate, BaseException)


def is_exception_construction(node: ast.AST) -> bool:
    if not isinstance(node, ast.Call):
        return False
    name: str | None = find_callee_name(node)
    return name is not None and (is_builtin_exception_name(name) or name.endswith(EXCEPTION_NAME_SUFFIXES))


def map_parents(tree: ast.Module) -> dict[ast.AST, ast.AST]:
    return {child: parent for parent in ast.walk(tree) for child in ast.iter_child_nodes(parent)}


def is_consumed_where_built(node: ast.AST, parents: dict[ast.AST, ast.AST]) -> bool:
    child: ast.AST = node
    parent: ast.AST | None = parents.get(child)
    while isinstance(parent, CONTAINER_TYPES):
        child, parent = parent, parents.get(parent)
    if isinstance(parent, ast.keyword):
        return True
    if isinstance(parent, ast.Call):
        return any(child is argument for argument in parent.args)
    if isinstance(parent, ast.Assign):
        return any(not isinstance(target, ast.Name) for target in parent.targets)
    return False


def list_inline_exception_lines(changed: ChangedFile) -> list[int]:
    tree: ast.Module | None = parse_python_source(changed.after_source)
    if tree is None:
        return []
    parents: dict[ast.AST, ast.AST] = map_parents(tree)
    return sorted(
        node.lineno
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and is_exception_construction(node)
        and node.lineno in changed.added_lines
        and is_consumed_where_built(node, parents)
    )


def describe_file_findings(path: str, lines: list[int]) -> str:
    shown: str = ", ".join(str(line) for line in lines[:MAX_LOCATIONS_SHOWN])
    return f"{path}: {len(lines)} exceptions built where they are consumed, first lines {shown}"


def check_no_inline_exceptions(review: ReviewInput) -> RuleResult:
    python_files: list[ChangedFile] = [c for c in review.changed_files if c.is_python]
    lines_by_path: dict[str, list[int]] = {c.path: list_inline_exception_lines(c) for c in python_files}
    offending: list[str] = [describe_file_findings(path, lines) for path, lines in lines_by_path.items() if lines]
    return summarize_rule(RULE_ID, SECTION, Verdict.WARN, offending, len(python_files), "python files")
