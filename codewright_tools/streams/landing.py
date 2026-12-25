import subprocess
from dataclasses import dataclass
from pathlib import Path

from codewright_tools.review.git_access import run_git
from codewright_tools.review_copy.execution import ReviewRuns, run_review_commands
from codewright_tools.review_copy.project_commands import ProjectCommands, read_project_commands
from codewright_tools.review_copy.report import compute_exit_code
from codewright_tools.review_copy.worktree import create_log_folder
from codewright_tools.streams.registry import Stream, StreamError, find_git_folder
from codewright_tools.streams.touched_paths import find_stream_base, list_changed_paths, list_paths_outside_touches


UNTESTED_REBASE_MARKER = "codewright-untested-rebase"


@dataclass(frozen=True)
class Landing:
    """`runs` is None when the target branch had not moved, so the stream's tree is the one already reviewed."""

    landed: bool
    commit_range: str
    runs: ReviewRuns | None


def read_commit(revision: str, checkout: Path) -> str:
    return run_git(["rev-parse", "--verify", f"{revision}^{{commit}}"], checkout).strip()


def validate_landing(stream: Stream) -> None:
    current_branch: str = run_git(["branch", "--show-current"], stream.main_checkout).strip()
    if current_branch != stream.target_branch:
        raise StreamError(f"{stream.main_checkout} is on {current_branch or 'no branch'}, not on {stream.target_branch}")
    uncommitted: set[str] = list_changed_paths("HEAD", stream.worktree)
    if uncommitted:
        raise StreamError(f"the stream holds uncommitted files: {', '.join(sorted(uncommitted))}")
    outside: list[str] = list_paths_outside_touches(stream)
    if outside:
        raise StreamError(f"the stream changed files outside what it touches: {', '.join(outside)}")
    if find_stream_base(stream) == read_commit("HEAD", stream.worktree):
        raise StreamError("the stream has no commit to land")


def find_untested_rebase_marker(stream: Stream) -> Path:
    """The marker outlives a failed landing: the stream stays rebased, on a tree no run has passed on."""
    return find_git_folder(stream.worktree) / UNTESTED_REBASE_MARKER


def rebase_onto_target(stream: Stream) -> None:
    try:
        run_git(["-c", "rebase.updateRefs=false", "rebase", stream.target_branch], stream.worktree)
    except subprocess.CalledProcessError as error:
        conflicts: str = run_git(["diff", "--name-only", "--diff-filter=U"], stream.worktree).strip()
        run_git(["rebase", "--abort"], stream.worktree)
        reason: str = f"conflicts in:\n{conflicts}" if conflicts else error.stderr
        raise StreamError(f"the rebase onto {stream.target_branch} failed and was undone; {reason}") from error


def run_project_commands(stream: Stream) -> ReviewRuns:
    commands: ProjectCommands = read_project_commands(stream.worktree)
    log_folder: Path = create_log_folder(stream.worktree)
    return run_review_commands(commands, stream.worktree, stream.worktree, log_folder)


def land_stream(stream: Stream) -> Landing:
    validate_landing(stream)
    target_commit: str = read_commit(stream.target_branch, stream.worktree)
    untested_rebase: Path = find_untested_rebase_marker(stream)
    if find_stream_base(stream) != target_commit:
        rebase_onto_target(stream)
        untested_rebase.touch()
    runs: ReviewRuns | None = run_project_commands(stream) if untested_rebase.exists() else None
    tip: str = read_commit("HEAD", stream.worktree)
    commit_range: str = f"{target_commit}..{tip}"
    if runs is not None and compute_exit_code(runs) != 0:
        return Landing(False, commit_range, runs)
    untested_rebase.unlink(missing_ok=True)
    # The tested commit, not the branch name: only what the suites ran on may land.
    run_git(["merge", "--ff-only", tip], stream.main_checkout)
    return Landing(True, commit_range, runs)
