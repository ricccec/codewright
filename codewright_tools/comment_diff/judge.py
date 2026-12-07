"""
The verdict on one file: the differences that make a change more than a change of prose, and whether its code moved to other lines.
"""
from dataclasses import dataclass, field

from codewright_tools.comment_diff.source_facts import SourceFacts

MAX_DIGIT_DIFFERENCES_SHOWN = 3


@dataclass(frozen=True)
class FileVerdict:
    path: str
    differences: tuple[str, ...] = field(default_factory=tuple)
    code_moved: bool = False

    @property
    def holds(self) -> bool:
        return not self.differences


def describe_first_difference_of_code(before: SourceFacts, after: SourceFacts) -> str:
    before_lines: list[str] = before.code_tree.splitlines()
    after_lines: list[str] = after.code_tree.splitlines()
    for position, (old, new) in enumerate(zip(before_lines, after_lines)):
        if old != new:
            return f"the code changed near line {position + 1} of its tree: {old.strip()!r} became {new.strip()!r}"
    shorter: str = "after" if len(after_lines) < len(before_lines) else "before"
    return f"the code changed: the tree {shorter} the change is shorter"


def list_digit_differences(label: str, before: tuple[tuple[str, ...], ...], after: tuple[tuple[str, ...], ...]) -> list[str]:
    differing: list[str] = [f"{label} {number + 1}: {old} became {new}" for number, (old, new) in enumerate(zip(before, after)) if old != new]
    return [f"digits of {text}" for text in differing[:MAX_DIGIT_DIFFERENCES_SHOWN]]


def find_differences(before: SourceFacts, after: SourceFacts, digits_may_change: bool) -> list[str]:
    differences: list[str] = []
    if before.code_tree != after.code_tree:
        differences.append(describe_first_difference_of_code(before, after))
    if before.comment_count != after.comment_count:
        differences.append(f"the comments went from {before.comment_count} to {after.comment_count}")
    if before.docstring_count != after.docstring_count:
        differences.append(f"the docstrings went from {before.docstring_count} to {after.docstring_count}")
    if before.pragma_comments != after.pragma_comments:
        differences.append(f"the pragma comments changed: {before.pragma_comments} became {after.pragma_comments}")
    if before.starts_with_byte_order_mark != after.starts_with_byte_order_mark:
        differences.append("the byte-order mark appeared or disappeared")
    if before.uses_carriage_return != after.uses_carriage_return:
        differences.append("the line endings changed")
    if not digits_may_change:
        differences.extend(list_digit_differences("comment", before.digits_of_comments, after.digits_of_comments))
        differences.extend(list_digit_differences("docstring", before.digits_of_docstrings, after.digits_of_docstrings))
    return differences


def judge_file(path: str, before: SourceFacts, after: SourceFacts, digits_may_change: bool = False) -> FileVerdict:
    differences: list[str] = find_differences(before, after, digits_may_change)
    code_moved: bool = before.code_positions != after.code_positions
    return FileVerdict(path=path, differences=tuple(differences), code_moved=code_moved)
