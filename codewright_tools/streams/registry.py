"""The open streams of a repository: each is a worktree and a branch on which one milestone is built.

A stream's record sits in git's own data for its worktree, so removing the worktree removes it too.
"""

import dataclasses
import json
import re
import string
from dataclasses import dataclass
from pathlib import Path

from codewright_tools.review.git_access import UTF8, run_git

RECORD_NAME = "codewright-stream.json"
MILESTONE_NUMBER_PATTERN = r"\d+[A-Za-z]?"
MILESTONE_DIGITS = 2


class StreamError(ValueError):
    pass


@dataclass(frozen=True)
class Stream:
    """`milestone` is normalized, such as "4" or "31b"; `touches` are paths relative to the repository's root."""

    milestone: str
    main_checkout: Path
    worktree: Path
    branch: str
    target_branch: str
    touches: tuple[str, ...]

    @property
    def name(self) -> str:
        return format_stream_name(self.milestone)


def normalize_milestone(text: str) -> str:
    if not re.fullmatch(MILESTONE_NUMBER_PATTERN, text):
        raise StreamError(f"{text}: expected a milestone number, with a letter after it at most, such as 4 or 31b")
    number, letter = split_milestone(text)
    return f"{number}{letter}"


def split_milestone(milestone: str) -> tuple[int, str]:
    digits: str = milestone.rstrip(string.ascii_letters)
    return int(digits), milestone[len(digits) :].lower()


def format_stream_name(milestone: str) -> str:
    number, letter = split_milestone(milestone)
    return f"milestone-{number:0{MILESTONE_DIGITS}d}{letter}"


def find_git_folder(checkout: Path) -> Path:
    return Path(run_git(["rev-parse", "--absolute-git-dir"], checkout).strip())


def find_common_git_folder(checkout: Path) -> Path:
    common_folder: str = run_git(["rev-parse", "--git-common-dir"], checkout).strip()
    return (checkout / common_folder).resolve()


def write_record(stream: Stream) -> None:
    record: dict[str, object] = dataclasses.asdict(stream)
    record_text: str = json.dumps(record, default=str, indent=2)
    (find_git_folder(stream.worktree) / RECORD_NAME).write_text(record_text, encoding=UTF8)


def read_record(record_path: Path) -> Stream:
    record: dict[str, object] = json.loads(record_path.read_text(encoding=UTF8))
    return Stream(
        milestone=str(record["milestone"]),
        main_checkout=Path(str(record["main_checkout"])),
        worktree=Path(str(record["worktree"])),
        branch=str(record["branch"]),
        target_branch=str(record["target_branch"]),
        touches=tuple(record["touches"]),  # type: ignore[arg-type]
    )


def list_open_streams(checkout: Path) -> list[Stream]:
    record_paths = find_common_git_folder(checkout).glob(f"worktrees/*/{RECORD_NAME}")
    recorded: list[Stream] = [read_record(record_path) for record_path in record_paths]
    return sorted((stream for stream in recorded if stream.worktree.is_dir()), key=lambda stream: split_milestone(stream.milestone))


def find_open_stream(milestone: str, checkout: Path) -> Stream:
    for stream in list_open_streams(checkout):
        if stream.milestone == milestone:
            return stream
    raise StreamError(f"milestone {milestone} has no open stream")


def find_stream_of_checkout(checkout: Path) -> Stream | None:
    record_path: Path = find_git_folder(checkout) / RECORD_NAME
    return read_record(record_path) if record_path.is_file() else None
