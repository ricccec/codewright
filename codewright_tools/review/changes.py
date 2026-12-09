from dataclasses import dataclass
from pathlib import Path

from codewright_tools.review.diff_parsing import parse_added_lines, parse_name_status
from codewright_tools.review.git_access import (
    list_untracked_paths,
    read_diff,
    read_file_at_revision,
    read_name_status,
    WORKING_TREE_BASE,
)

PYTHON_SUFFIX = ".py"
BYTE_ORDER_MARK = "\ufeff"


@dataclass(frozen=True)
class ChangedFile:
    path: str
    is_new: bool
    before_source: str
    after_source: str
    added_lines: dict[int, str]

    @property
    def is_python(self) -> bool:
        return self.path.endswith(PYTHON_SUFFIX)


def read_working_tree_file(path: str, repo: Path) -> str:
    return (repo / path).read_text(encoding="utf-8", errors="replace")


def load_changed_file(
    path: str,
    previous_path: str | None,
    base: str,
    target: str | None,
    added_lines: dict[int, str],
    repo: Path,
) -> ChangedFile:
    is_new: bool = previous_path is None
    if not path.endswith(PYTHON_SUFFIX):
        return ChangedFile(path, is_new, "", "", added_lines)
    before: str = "" if previous_path is None else read_file_at_revision(base, previous_path, repo)
    after: str = read_working_tree_file(path, repo) if target is None else read_file_at_revision(target, path, repo)
    return ChangedFile(path, is_new, before.removeprefix(BYTE_ORDER_MARK), after.removeprefix(BYTE_ORDER_MARK), added_lines)


def collect_changed_files(base: str, target: str | None, repo: Path) -> list[ChangedFile]:
    previous_paths: dict[str, str | None] = parse_name_status(read_name_status(base, target, repo))
    added_by_path: dict[str, dict[int, str]] = parse_added_lines(read_diff(base, target, repo))
    return [
        load_changed_file(path, previous, base, target, added_by_path.get(path, {}), repo)
        for path, previous in previous_paths.items()
    ]


def collect_untracked_files(repo: Path, untracked_at_start: frozenset[str]) -> list[ChangedFile]:
    untracked: list[ChangedFile] = []
    for path in list_untracked_paths(repo):
        if path in untracked_at_start:
            continue
        is_python: bool = path.endswith(PYTHON_SUFFIX)
        source: str = read_working_tree_file(path, repo).removeprefix(BYTE_ORDER_MARK) if is_python else ""
        added_lines: dict[int, str] = dict(enumerate(source.splitlines(), start=1))
        untracked.append(ChangedFile(path, True, "", source, added_lines))
    return untracked


def collect_working_tree_files(repo: Path, untracked_at_start: frozenset[str]) -> list[ChangedFile]:
    tracked: list[ChangedFile] = collect_changed_files(WORKING_TREE_BASE, None, repo)
    return tracked + collect_untracked_files(repo, untracked_at_start)
