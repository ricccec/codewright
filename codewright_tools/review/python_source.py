import ast

SOURCE_TREE_SEGMENT = "src"
TEST_FILE_PREFIX = "test_"
TEST_FOLDER_SEGMENT = "tests"
CONTRACT_CASE_FOLDER_SEGMENTS: tuple[str, str] = ("store", "contract")
INIT_MODULE = "__init__.py"
FUTURE_MODULE = "__future__"
ALL_NAME = "__all__"


def is_source_path(path: str) -> bool:
    return SOURCE_TREE_SEGMENT in path.split("/")[:-1]


def is_test_path(path: str) -> bool:
    segments: list[str] = path.split("/")
    return TEST_FOLDER_SEGMENT in segments[:-1] or segments[-1].startswith(TEST_FILE_PREFIX)


def is_contract_case_path(path: str) -> bool:
    segments: list[str] = path.split("/")[:-1]
    pairs: list[tuple[str, str]] = list(zip(segments, segments[1:]))
    return CONTRACT_CASE_FOLDER_SEGMENTS in pairs


def parse_python_source(source: str) -> ast.Module | None:
    try:
        return ast.parse(source)
    except (SyntaxError, ValueError):
        return None


def list_imported_names(tree: ast.Module) -> set[str]:
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module == FUTURE_MODULE:
            continue
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            names.update(read_bound_import_name(alias) for alias in node.names if alias.name != "*")
    return names


def read_bound_import_name(alias: ast.alias) -> str:
    return alias.asname or alias.name.split(".")[0]


def is_all_name(target: ast.expr) -> bool:
    return isinstance(target, ast.Name) and target.id == ALL_NAME


def read_value_assigned_to_all(node: ast.stmt) -> ast.expr | None:
    if isinstance(node, ast.Assign) and any(is_all_name(target) for target in node.targets):
        return node.value
    if isinstance(node, ast.AnnAssign) and is_all_name(node.target):
        return node.value
    return None


def list_names_exported_in_all(tree: ast.Module) -> set[str]:
    exported: set[str] = set()
    for node in tree.body:
        value: ast.expr | None = read_value_assigned_to_all(node)
        if isinstance(value, (ast.List, ast.Tuple)):
            exported.update(item.value for item in value.elts if isinstance(item, ast.Constant) and isinstance(item.value, str))
    return exported


def list_used_names(tree: ast.Module) -> set[str]:
    referenced: set[str] = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
    return referenced | list_names_exported_in_all(tree)


def list_unused_imports(source: str) -> set[str]:
    tree: ast.Module | None = parse_python_source(source)
    if tree is None:
        return set()
    return list_imported_names(tree) - list_used_names(tree)


def list_function_definitions(tree: ast.AST, prefix: str = "") -> dict[str, int]:
    found: dict[str, int] = {}
    for child in ast.iter_child_nodes(tree):
        if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
            qualified: str = prefix + child.name
            found[qualified] = child.lineno
            found.update(list_function_definitions(child, qualified + "."))
        elif isinstance(child, ast.ClassDef):
            found.update(list_function_definitions(child, prefix + child.name + "."))
        else:
            found.update(list_function_definitions(child, prefix))
    return found
