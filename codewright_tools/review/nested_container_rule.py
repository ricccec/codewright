import ast

from codewright_tools.review.binding_rule import MAX_LOCATIONS_SHOWN
from codewright_tools.review.changes import ChangedFile
from codewright_tools.review.findings import RuleResult, Verdict, summarize_rule
from codewright_tools.review.python_source import parse_python_source
from codewright_tools.review.review_input import ReviewInput

SECTION = "Python"
RULE_ID = "A11"
MAX_CONTAINER_DEPTH = 2
CONTAINER_NAMES: frozenset[str] = frozenset(
    {
        "dict", "list", "set", "frozenset", "tuple", "defaultdict", "OrderedDict",
        "Dict", "List", "Set", "FrozenSet", "Tuple", "DefaultDict",
        "Mapping", "MutableMapping", "Sequence", "MutableSequence", "Collection", "Iterable", "Iterator",
        "AbstractSet", "MutableSet",
    }
)


def read_subscripted_name(node: ast.Subscript) -> str | None:
    value: ast.expr = node.value
    if isinstance(value, ast.Attribute):
        return value.attr
    return value.id if isinstance(value, ast.Name) else None


def measure_container_depth(node: ast.AST) -> int:
    deepest_child: int = max((measure_container_depth(child) for child in ast.iter_child_nodes(node)), default=0)
    is_container: bool = isinstance(node, ast.Subscript) and read_subscripted_name(node) in CONTAINER_NAMES
    return deepest_child + 1 if is_container else deepest_child


def list_annotations(tree: ast.Module) -> list[ast.expr]:
    annotations: list[ast.expr] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.AnnAssign):
            annotations.append(node.annotation)
        elif isinstance(node, ast.arg) and node.annotation is not None:
            annotations.append(node.annotation)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.returns is not None:
            annotations.append(node.returns)
    return annotations


def list_deeply_nested_annotation_lines(changed: ChangedFile) -> list[int]:
    tree: ast.Module | None = parse_python_source(changed.after_source)
    if tree is None:
        return []
    return sorted(
        {
            annotation.lineno
            for annotation in list_annotations(tree)
            if annotation.lineno in changed.added_lines and measure_container_depth(annotation) > MAX_CONTAINER_DEPTH
        }
    )


def describe_file_findings(path: str, lines: list[int]) -> str:
    shown: str = ", ".join(str(line) for line in lines[:MAX_LOCATIONS_SHOWN])
    return f"{path}: {len(lines)} annotations nest three or more containers, first lines {shown}"


def check_no_deeply_nested_containers(review: ReviewInput) -> RuleResult:
    python_files: list[ChangedFile] = [c for c in review.changed_files if c.is_python]
    lines_by_path: dict[str, list[int]] = {c.path: list_deeply_nested_annotation_lines(c) for c in python_files}
    offending: list[str] = [describe_file_findings(path, lines) for path, lines in lines_by_path.items() if lines]
    return summarize_rule(RULE_ID, SECTION, Verdict.WARN, offending, len(python_files), "python files")
