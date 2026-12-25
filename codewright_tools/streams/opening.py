import os
import subprocess
from pathlib import Path

from codewright_tools.review.git_access import UTF8, run_git
from codewright_tools.review.project_config import CONFIG_RELATIVE_PATH, read_project_config
from codewright_tools.streams.registry import (
    Stream,
    StreamError,
    find_common_git_folder,
    find_git_folder,
    format_stream_name,
    list_open_streams,
    write_record,
)
from codewright_tools.streams.touched_paths import (
    is_within_any,
    list_changed_paths,
    list_overlaps,
    normalize_touched_path,
)

WORKTREES_FOLDER = ".claude/worktrees"
BRANCH_PREFIX = "codewright/"
SETUP_KEY = "stream_setup"
MAX_STREAMS_KEY = "max_streams"
REPOSITORIES_KEY = "repositories"
MAIN_CHECKOUT_VARIABLE = "CODEWRIGHT_MAIN_CHECKOUT"
SETUP_OUTPUT_TAIL_CHARACTERS = 3000


def read_current_branch(checkout: Path) -> str:
    branch: str = run_git(["branch", "--show-current"], checkout).strip()
    if not branch:
        raise StreamError(f"{checkout} is on no branch, so a stream would have nowhere to land")
    return branch


def plan_stream(milestone: int, touches: list[str], main_checkout: Path) -> Stream:
    name: str = format_stream_name(milestone)
    return Stream(
        milestone=milestone,
        main_checkout=main_checkout,
        worktree=main_checkout / WORKTREES_FOLDER / name,
        branch=BRANCH_PREFIX + name,
        target_branch=read_current_branch(main_checkout),
        touches=tuple(normalize_touched_path(path) for path in touches),
    )


def list_overlaps_with_other_streams(stream: Stream) -> list[str]:
    return [
        f"{touched} overlaps {other}, which the stream of milestone {opened.milestone} touches"
        for opened in list_open_streams(stream.main_checkout)
        if opened.milestone != stream.milestone
        for touched, other in list_overlaps(stream.touches, opened.touches)
    ]


def list_streams_of_same_milestone(planned: Stream) -> list[str]:
    return [
        f"milestone {planned.milestone} already has an open stream: {opened.worktree}"
        for opened in list_open_streams(planned.main_checkout)
        if opened.milestone == planned.milestone
    ]


def read_max_streams(config: dict[str, object]) -> int:
    value: object = config.get(MAX_STREAMS_KEY, 0)
    if not isinstance(value, int):
        raise StreamError(f"{CONFIG_RELATIVE_PATH}: {MAX_STREAMS_KEY} must be a number")
    return value


def list_limit_problems(planned: Stream, config: dict[str, object]) -> list[str]:
    allowed: int = read_max_streams(config)
    opened: int = len(list_open_streams(planned.main_checkout))
    if opened < allowed:
        return []
    return [f"{opened} streams are open, and {MAX_STREAMS_KEY} in {CONFIG_RELATIVE_PATH} allows {allowed}"]


def list_uncommitted_touched_paths(planned: Stream) -> list[str]:
    uncommitted: set[str] = list_changed_paths("HEAD", planned.main_checkout)
    return sorted(path for path in uncommitted if is_within_any(path, planned.touches))


def validate_opening(planned: Stream, config: dict[str, object]) -> None:
    if find_git_folder(planned.main_checkout).resolve() != find_common_git_folder(planned.main_checkout):
        raise StreamError(f"open a stream from the main checkout, not from the worktree {planned.main_checkout}")
    if config.get(REPOSITORIES_KEY):
        raise StreamError(f"{CONFIG_RELATIVE_PATH} lists {REPOSITORIES_KEY}: streams work in a single repository only")
    problems: list[str] = [
        *list_limit_problems(planned, config),
        *list_streams_of_same_milestone(planned),
        *list_overlaps_with_other_streams(planned),
        *[f"{path}: uncommitted, so the stream would start without it" for path in list_uncommitted_touched_paths(planned)],
    ]
    if problems:
        raise StreamError("\n".join(problems))


def is_ignored(path: Path, checkout: Path) -> bool:
    completed: subprocess.CompletedProcess[bytes] = subprocess.run(["git", "check-ignore", "-q", str(path)], cwd=checkout)
    return completed.returncode == 0


def ignore_worktrees_folder(worktree: Path, main_checkout: Path) -> None:
    if is_ignored(worktree, main_checkout):
        return
    exclude_file: Path = find_common_git_folder(main_checkout) / "info" / "exclude"
    exclude_file.parent.mkdir(exist_ok=True)
    with exclude_file.open("a", encoding=UTF8) as exclude:
        exclude.write(f"\n/{WORKTREES_FOLDER}/\n")


def run_setup_command(command: str, worktree: Path, main_checkout: Path) -> None:
    completed: subprocess.CompletedProcess[str] = subprocess.run(
        command,
        shell=True,
        cwd=worktree,
        env={**os.environ, MAIN_CHECKOUT_VARIABLE: str(main_checkout)},
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        errors="replace",
    )
    if completed.returncode != 0:
        output_tail: str = completed.stdout[-SETUP_OUTPUT_TAIL_CHARACTERS:]
        raise StreamError(f"{SETUP_KEY} failed with exit {completed.returncode}, so the worktree was removed:\n{output_tail}")
    left_behind: set[str] = list_changed_paths("HEAD", worktree)
    if left_behind:
        raise StreamError(f"{SETUP_KEY} left files git does not ignore, so the worktree was removed: {', '.join(sorted(left_behind))}")


def set_up_worktree(worktree: Path, main_checkout: Path, config: dict[str, object]) -> None:
    setup_command: object = config.get(SETUP_KEY)
    if setup_command:
        run_setup_command(str(setup_command), worktree, main_checkout)


def open_stream(milestone: int, touches: list[str], main_checkout: Path) -> Stream:
    config: dict[str, object] = read_project_config(main_checkout)
    stream: Stream = plan_stream(milestone, touches, main_checkout)
    validate_opening(stream, config)
    ignore_worktrees_folder(stream.worktree, main_checkout)
    run_git(["worktree", "add", "-b", stream.branch, str(stream.worktree), "HEAD"], main_checkout)
    try:
        write_record(stream)
        set_up_worktree(stream.worktree, main_checkout, config)
    except BaseException:
        run_git(["worktree", "remove", "--force", str(stream.worktree)], main_checkout)
        run_git(["branch", "-D", stream.branch], main_checkout)
        raise
    return stream
