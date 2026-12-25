from pathlib import Path, PurePosixPath

from codewright_tools.review.git_access import run_git
from codewright_tools.streams.registry import Stream, StreamError

PATH_SEPARATOR = "\0"


def normalize_touched_path(path: str) -> str:
    normalized: PurePosixPath = PurePosixPath(path)
    if normalized.is_absolute() or ".." in normalized.parts:
        raise StreamError(f"{path}: expected a path relative to the repository root")
    return str(normalized)


def is_within(path: str, touched: str) -> bool:
    return PurePosixPath(path).is_relative_to(PurePosixPath(touched))


def is_within_any(path: str, touches: tuple[str, ...]) -> bool:
    return any(is_within(path, touched) for touched in touches)


def list_overlaps(touches: tuple[str, ...], other_touches: tuple[str, ...]) -> list[tuple[str, str]]:
    return [
        (touched, other)
        for touched in touches
        for other in other_touches
        if is_within(touched, other) or is_within(other, touched)
    ]


def split_paths(listing: str) -> set[str]:
    return {path for path in listing.split(PATH_SEPARATOR) if path}


def list_changed_paths(base: str, checkout: Path) -> set[str]:
    tracked: str = run_git(["diff", "--name-only", "--no-renames", "-z", base], checkout)
    untracked: str = run_git(["ls-files", "--others", "--exclude-standard", "-z"], checkout)
    return split_paths(tracked) | split_paths(untracked)


def find_stream_base(stream: Stream) -> str:
    return run_git(["merge-base", stream.target_branch, "HEAD"], stream.worktree).strip()


def list_paths_outside_touches(stream: Stream) -> list[str]:
    changed: set[str] = list_changed_paths(find_stream_base(stream), stream.worktree)
    return sorted(path for path in changed if not is_within_any(path, stream.touches))
