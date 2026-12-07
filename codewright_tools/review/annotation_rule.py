import ast

from codewright_tools.review.binding_rule import MAX_LOCATIONS_SHOWN, find_callee_root, list_module_callable_names
from codewright_tools.review.changes import ChangedFile
from codewright_tools.review.findings import RuleResult, Verdict, summarize_rule
from codewright_tools.review.python_source import parse_python_source
from codewright_tools.review.review_input import ReviewInput

SECTION = "Expressions"
RULE_ID = "A7c"
NESTED_SCOPES = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)


def unwrap_await(value: ast.expr) -> ast.expr:
    return value.value if isinstance(value, ast.Await) else value


def is_unannotated_call_binding(node: ast.AST, user_names: set[str], annotated_names: set[str]) -> bool:
    if not isinstance(node, ast.Assign) or len(node.targets) != 1 or not isinstance(node.targets[0], ast.Name):
        return False
    if node.targets[0].id in annotated_names:
        return False
    value: ast.expr = unwrap_await(node.value)
    return isinstance(value, ast.Call) and find_callee_root(value) in user_names


def list_nodes_of_scope(scope: ast.AST) -> list[ast.AST]:
    nodes: list[ast.AST] = []
    pending: list[ast.AST] = list(ast.iter_child_nodes(scope))
    while pending:
        node: ast.AST = pending.pop()
        nodes.append(node)
        if not isinstance(node, NESTED_SCOPES):
            pending.extend(ast.iter_child_nodes(node))
    return nodes


def list_annotated_names_of_scope(scope: ast.AST, nodes: list[ast.AST], module_annotated_names: set[str]) -> set[str]:
    annotated: set[str] = {node.target.id for node in nodes if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name)}
    annotated |= {name for node in nodes if isinstance(node, ast.Global) for name in node.names if name in module_annotated_names}
    if isinstance(scope, (ast.FunctionDef, ast.AsyncFunctionDef)):
        arguments: ast.arguments = scope.args
        parameters: list[ast.arg | None] = [*arguments.posonlyargs, *arguments.args, *arguments.kwonlyargs, arguments.vararg, arguments.kwarg]
        annotated |= {parameter.arg for parameter in parameters if parameter is not None and parameter.annotation is not None}
    return annotated


def list_unannotated_binding_lines(changed: ChangedFile) -> list[int]:
    tree: ast.Module | None = parse_python_source(changed.after_source)
    if tree is None:
        return []
    user_names: set[str] = list_module_callable_names(tree)
    scopes: list[ast.AST] = [tree, *(node for node in ast.walk(tree) if isinstance(node, NESTED_SCOPES))]
    module_annotated_names: set[str] = list_annotated_names_of_scope(tree, list_nodes_of_scope(tree), set())
    lines: list[int] = []
    for scope in scopes:
        nodes: list[ast.AST] = list_nodes_of_scope(scope)
        annotated_names: set[str] = list_annotated_names_of_scope(scope, nodes, module_annotated_names)
        lines += [
            node.lineno
            for node in nodes
            if isinstance(node, ast.Assign)
            and is_unannotated_call_binding(node, user_names, annotated_names)
            and node.lineno in changed.added_lines
        ]
    return sorted(lines)


def describe_file_findings(path: str, lines: list[int]) -> str:
    shown: str = ", ".join(str(line) for line in lines[:MAX_LOCATIONS_SHOWN])
    return f"{path}: {len(lines)} call results bound without an annotation, first lines {shown}"


def check_no_unannotated_call_bindings(review: ReviewInput) -> RuleResult:
    python_files: list[ChangedFile] = [c for c in review.changed_files if c.is_python]
    lines_by_path: dict[str, list[int]] = {c.path: list_unannotated_binding_lines(c) for c in python_files}
    offending: list[str] = [describe_file_findings(path, lines) for path, lines in lines_by_path.items() if lines]
    return summarize_rule(RULE_ID, SECTION, Verdict.WARN, offending, len(python_files), "python files")
