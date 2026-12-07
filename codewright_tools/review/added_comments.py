import io
import tokenize
from dataclasses import dataclass

from codewright_tools.review.changes import ChangedFile

COMMENT_MARKER = "#"


@dataclass(frozen=True)
class AddedComment:
    path: str
    line: int
    text: str
    is_full_line: bool


def list_comment_tokens(source: str) -> list[tokenize.TokenInfo]:
    readline = io.StringIO(source).readline
    try:
        return [token for token in tokenize.generate_tokens(readline) if token.type == tokenize.COMMENT]
    except (tokenize.TokenError, SyntaxError):
        return []


def collect_added_comments(changed_files: list[ChangedFile]) -> list[AddedComment]:
    comments: list[AddedComment] = []
    for changed in changed_files:
        if not changed.is_python:
            continue
        for token in list_comment_tokens(changed.after_source):
            line_number: int = token.start[0]
            if line_number not in changed.added_lines:
                continue
            text: str = token.string.lstrip(COMMENT_MARKER).strip()
            is_full_line: bool = token.line.strip().startswith(COMMENT_MARKER)
            comments.append(AddedComment(changed.path, line_number, text, is_full_line))
    return comments
