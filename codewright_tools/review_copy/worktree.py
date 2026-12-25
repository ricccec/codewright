import shutil
from pathlib import Path

from codewright_tools.review.git_access import run_git
from codewright_tools.review_copy.request import CopyRequest

PATH_SEPARATOR = "\0"
LOG_FOLDER = "codewright-logs"


def split_paths(listing: str) -> set[str]:
    return {path for path in listing.split(PATH_SEPARATOR) if path}


def list_changed_paths(repo: Path) -> set[str]:
    tracked: str = run_git(["diff", "--name-only", "--no-renames", "-z", "HEAD"], repo)
    untracked: str = run_git(["ls-files", "--others", "--exclude-standard", "-z"], repo)
    return split_paths(tracked) | split_paths(untracked)


def list_unnamed_changes(request: CopyRequest) -> list[str]:
    return sorted(list_changed_paths(request.repo) - {*request.copied, *request.deleted})


def copy_file(relative: str, request: CopyRequest) -> None:
    target: Path = request.scratch / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    target.unlink(missing_ok=True)
    shutil.copy2(request.repo / relative, target, follow_symlinks=False)


def link_path(relative: str, request: CopyRequest) -> None:
    link: Path = request.scratch / relative
    link.parent.mkdir(parents=True, exist_ok=True)
    link.symlink_to(request.repo / relative)


def stage_reviewed_files(request: CopyRequest) -> None:
    reviewed: list[str] = [*request.copied, *request.deleted]
    if reviewed:
        run_git(["--literal-pathspecs", "add", "--all", "--", *reviewed], request.scratch)


def fill_review_copy(request: CopyRequest) -> None:
    for relative in request.deleted:
        (request.scratch / relative).unlink()
    for relative in request.copied:
        copy_file(relative, request)
    # Staged before the links exist, so the index holds the reviewed tree and nothing else.
    stage_reviewed_files(request)
    for relative in request.linked:
        link_path(relative, request)


def create_review_copy(request: CopyRequest) -> None:
    run_git(["worktree", "add", "--detach", str(request.scratch), "HEAD"], request.repo)
    try:
        fill_review_copy(request)
    except BaseException:
        run_git(["worktree", "remove", "--force", str(request.scratch)], request.repo)
        raise


def create_log_folder(scratch: Path) -> Path:
    """The folder sits in git's own data for the copy: no suite sees it, and it goes when the copy is removed."""
    git_folder: Path = scratch / run_git(["rev-parse", "--absolute-git-dir"], scratch).strip()
    log_folder: Path = git_folder / LOG_FOLDER
    log_folder.mkdir(exist_ok=True)
    return log_folder
