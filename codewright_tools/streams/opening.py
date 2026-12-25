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


def list_conflicts_with_open_streams(planned: Stream) -> list[str]:
    conflicts: list[str] = []
    for stream in list_open_streams(planned.main_checkout):
        if stream.milestone == planned.milestone:
            conflicts.append(f"milestone {planned.milestone} already has an open stream: {stream.worktree}")
            continue
        conflicts.extend(
            f"{touched} overlaps {other}, which the stream of milestone {stream.milestone} touches"
            for touched, other in list_overlaps(planned.touches, stream.touches)
        )
    return conflicts


def list_uncommitted_touched_paths(planned: Stream) -> list[str]:
    uncommitted: set[str] = list_changed_paths("HEAD", planned.main_checkout)
    return sorted(path for path in uncommitted if is_within_any(path, planned.touches))


def validate_opening(planned: Stream, config: dict[str, object]) -> None:
    if find_git_folder(planned.main_checkout).resolve() != find_common_git_folder(planned.main_checkout):
        raise StreamError(f"open a stream from the main checkout, not from the worktree {planned.main_checkout}")
    if config.get(REPOSITORIES_KEY):
        raise StreamError(f"{CONFIG_RELATIVE_PATH} lists {REPOSITORIES_KEY}: streams work in a single repository only")
    problems: list[str] = [
        *list_conflicts_with_open_streams(planned),
        *[f"{path}: uncommitted, so the stream would start without it" for path in list_uncommitted_touched_paths(planned)],
    ]
    if problems:
        raise StreamError("\n".join(problems))


def is_ignored(path: Path, checkout: Path) -> bool:
    completed: subprocess.CompletedProcess[bytes] = subprocess.run(["git", "check-ignore", "-q", str(path)], cwd=checkout)
    return completed.returncode == 0


def ignore_worktrees_folder(planned: Stream) -> None:
    if is_ignored(planned.worktree, planned.main_checkout):
        return
    exclude_file: Path = find_common_git_folder(planned.main_checkout) / "info" / "exclude"
    exclude_file.parent.mkdir(exist_ok=True)
    with exclude_file.open("a", encoding=UTF8) as exclude:
        exclude.write(f"\n/{WORKTREES_FOLDER}/\n")


def run_setup_command(command: str, stream: Stream) -> None:
    completed: subprocess.CompletedProcess[str] = subprocess.run(
        command,
        shell=True,
        cwd=stream.worktree,
        env={**os.environ, MAIN_CHECKOUT_VARIABLE: str(stream.main_checkout)},
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        errors="replace",
    )
    if completed.returncode != 0:
        output_tail: str = completed.stdout[-SETUP_OUTPUT_TAIL_CHARACTERS:]
        raise StreamError(f"{SETUP_KEY} failed with exit {completed.returncode}, so no stream is open:\n{output_tail}")
    left_behind: set[str] = list_changed_paths("HEAD", stream.worktree)
    if left_behind:
        raise StreamError(f"{SETUP_KEY} left files git does not ignore, so no stream is open: {', '.join(sorted(left_behind))}")


def fill_worktree(stream: Stream, config: dict[str, object]) -> None:
    write_record(stream)
    setup_command: object = config.get(SETUP_KEY)
    if setup_command:
        run_setup_command(str(setup_command), stream)


def open_stream(milestone: int, touches: list[str], main_checkout: Path) -> Stream:
    config: dict[str, object] = read_project_config(main_checkout)
    stream: Stream = plan_stream(milestone, touches, main_checkout)
    validate_opening(stream, config)
    ignore_worktrees_folder(stream)
    run_git(["worktree", "add", "-b", stream.branch, str(stream.worktree), "HEAD"], main_checkout)
    try:
        fill_worktree(stream, config)
    except BaseException:
        run_git(["worktree", "remove", "--force", str(stream.worktree)], main_checkout)
        run_git(["branch", "-D", stream.branch], main_checkout)
        raise
    return stream
