"""
Proves that a change touches only comments and docstrings of Python files: `codewright-comment-diff [--base REV] [PREFIX ...]`
compares each changed file with its state at the base by the code tree without prose, the comments' and docstrings' counts and pragmas
and the digits they hold, and says which files have code on other lines. A file outside the prefixes, a file that is not Python and a
file added or deleted are failures.
"""
import argparse
import sys
from collections.abc import Sequence
from pathlib import Path

from codewright_tools.comment_diff.changed_files import MODIFIED_STATUS, ChangedFile, list_changed_files, read_file_at_revision, read_file_in_working_tree
from codewright_tools.comment_diff.judge import FileVerdict, judge_file
from codewright_tools.comment_diff.source_facts import SourceFacts, read_source_facts

HOLDING_EXIT_CODE = 0
BROKEN_EXIT_CODE = 1
PYTHON_SUFFIX = ".py"


def build_argument_parser() -> argparse.ArgumentParser:
    parser: argparse.ArgumentParser = argparse.ArgumentParser(prog="codewright-comment-diff")
    parser.add_argument("--base", default="HEAD", help="the revision the working tree is compared with")
    parser.add_argument("--repo", type=Path, default=Path.cwd(), help="the repository")
    parser.add_argument("--allow", action="append", default=[], help="a changed file that is not Python and may change")
    parser.add_argument("--allow-digit-changes", action="append", default=[], help="a Python file whose comments may change a number")
    parser.add_argument("prefixes", nargs="*", help="the paths the change may touch; any other changed file fails")
    return parser


def judge_changed_file(changed: ChangedFile, base: str, repo: Path, digit_files: set[str]) -> FileVerdict:
    if changed.status != MODIFIED_STATUS:
        return FileVerdict(changed.path, (f"the file is not modified (git status {changed.status})",))
    before: SourceFacts = read_source_facts(read_file_at_revision(base, changed.path, repo))
    after: SourceFacts = read_source_facts(read_file_in_working_tree(changed.path, repo))
    return judge_file(changed.path, before, after, changed.path in digit_files)


def judge_every_changed_file(arguments: argparse.Namespace) -> list[FileVerdict]:
    verdicts: list[FileVerdict] = []
    allowed: set[str] = set(arguments.allow)
    digit_files: set[str] = set(arguments.allow_digit_changes)
    for changed in list_changed_files(arguments.base, arguments.repo):
        if arguments.prefixes and not changed.path.startswith(tuple(arguments.prefixes)):
            verdicts.append(FileVerdict(changed.path, ("the file is outside the paths of the change",)))
        elif not changed.path.endswith(PYTHON_SUFFIX):
            differences: tuple[str, ...] = () if changed.path in allowed else ("the file is not Python and is not allowed",)
            verdicts.append(FileVerdict(changed.path, differences))
        else:
            verdicts.append(judge_changed_file(changed, arguments.base, arguments.repo, digit_files))
    return verdicts


def render_verdicts(verdicts: list[FileVerdict]) -> str:
    lines: list[str] = []
    for verdict in verdicts:
        if not verdict.holds:
            lines.extend(f"FAIL {verdict.path}: {difference}" for difference in verdict.differences)
        elif verdict.code_moved:
            lines.append(f"MOVED {verdict.path}: the code is on other lines")
    failed: int = sum(1 for verdict in verdicts if not verdict.holds)
    moved: int = sum(1 for verdict in verdicts if verdict.holds and verdict.code_moved)
    lines.append(f"{len(verdicts)} files changed: {len(verdicts) - failed} hold ({moved} with code on other lines), {failed} fail")
    return "\n".join(lines)


def main(argv: Sequence[str] | None = None) -> int:
    arguments: argparse.Namespace = build_argument_parser().parse_args(argv)
    verdicts: list[FileVerdict] = judge_every_changed_file(arguments)
    print(render_verdicts(verdicts))
    return HOLDING_EXIT_CODE if all(verdict.holds for verdict in verdicts) else BROKEN_EXIT_CODE


if __name__ == "__main__":
    sys.exit(main())
