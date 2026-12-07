"""
What a Python file says apart from its prose: the code tree with every bare string statement taken out (docstrings and
the strings that stand where a comment would), where each node of that code sits, and the facts about the prose that a
translation must not change: how many comments and docstrings there are, the pragma comments byte for byte, and the digits
each of them holds. A byte-order mark and the line-ending style are facts too.
"""
import ast
import io
import re
import tokenize
from collections import deque
from dataclasses import dataclass

BYTE_ORDER_MARK = b"\xef\xbb\xbf"
CARRIAGE_RETURN_LINE_FEED = b"\r\n"
PRAGMA_PATTERN: re.Pattern[str] = re.compile(r"^#(!|\s*(noqa|type:|pyright:|pragma|fmt:|isort:|pylint:|ruff:|mypy:|-\*-|coding[:=]))")
DIGITS_PATTERN: re.Pattern[str] = re.compile(r"\d+")
SYNTAX_ERROR_MARK = "<syntax error>"


@dataclass(frozen=True)
class SourceFacts:
    code_tree: str
    code_positions: tuple[tuple[str, int, int], ...]
    comment_count: int
    docstring_count: int
    pragma_comments: tuple[str, ...]
    digits_of_comments: tuple[tuple[str, ...], ...]
    digits_of_docstrings: tuple[tuple[str, ...], ...]
    starts_with_byte_order_mark: bool
    uses_carriage_return: bool


def is_prose_statement(node: ast.AST) -> bool:
    return isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) and isinstance(node.value.value, str)


class ProseRemover(ast.NodeTransformer):
    def generic_visit(self, node: ast.AST) -> ast.AST:
        super().generic_visit(node)
        for field in ("body", "orelse", "finalbody"):
            statements: object = getattr(node, field, None)
            if isinstance(statements, list) and statements:
                kept: list[ast.stmt] = [statement for statement in statements if not is_prose_statement(statement)]
                setattr(node, field, kept or [ast.Pass()])
        return node


def collect_prose_texts(tree: ast.AST) -> list[str]:
    texts: list[str] = []
    for node in ast.walk(tree):
        if is_prose_statement(node):
            constant: ast.Constant = node.value  # type: ignore[attr-defined]
            texts.append(str(constant.value))
    return texts


def collect_code_positions(tree: ast.AST) -> tuple[tuple[str, int, int], ...]:
    positions: list[tuple[str, int, int]] = []
    pending: deque[ast.AST] = deque([tree])
    while pending:
        node: ast.AST = pending.popleft()
        if is_prose_statement(node):
            continue
        line: int | None = getattr(node, "lineno", None)
        if line is not None:
            positions.append((type(node).__name__, line, getattr(node, "col_offset", 0)))
        pending.extend(ast.iter_child_nodes(node))
    return tuple(positions)


def collect_comments(text: str) -> list[str]:
    readline = io.StringIO(text).readline
    return [token.string for token in tokenize.generate_tokens(readline) if token.type == tokenize.COMMENT]


def read_digits(text: str) -> tuple[str, ...]:
    return tuple(DIGITS_PATTERN.findall(text))


def read_source_facts(raw: bytes) -> SourceFacts:
    text: str = raw.decode("utf-8-sig")
    tree: ast.Module = ast.parse(text)
    comments: list[str] = collect_comments(text)
    docstrings: list[str] = collect_prose_texts(tree)
    positions: tuple[tuple[str, int, int], ...] = collect_code_positions(tree)
    code: ast.AST = ProseRemover().visit(tree)
    return SourceFacts(
        code_tree=ast.dump(code, indent=1),
        code_positions=positions,
        comment_count=len(comments),
        docstring_count=len(docstrings),
        pragma_comments=tuple(comment for comment in comments if PRAGMA_PATTERN.match(comment)),
        digits_of_comments=tuple(read_digits(comment) for comment in comments),
        digits_of_docstrings=tuple(read_digits(docstring) for docstring in docstrings),
        starts_with_byte_order_mark=raw.startswith(BYTE_ORDER_MARK),
        uses_carriage_return=CARRIAGE_RETURN_LINE_FEED in raw,
    )
