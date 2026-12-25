from codewright_tools.review.git_access import run_git
from codewright_tools.streams.registry import Stream, StreamError
from codewright_tools.streams.touched_paths import list_changed_paths


def list_unlanded_work(stream: Stream) -> list[str]:
    commits: str = run_git(["log", "--format=commit %h %s", f"{stream.target_branch}..HEAD"], stream.worktree)
    uncommitted: set[str] = list_changed_paths("HEAD", stream.worktree)
    return [*commits.splitlines(), *[f"uncommitted {path}" for path in sorted(uncommitted)]]


def close_stream(stream: Stream, discard: bool) -> None:
    unlanded: list[str] = list_unlanded_work(stream)
    if unlanded and not discard:
        raise StreamError("\n".join(["closing would lose work that has not landed (--discard drops it):", *unlanded]))
    run_git(["worktree", "remove", "--force", str(stream.worktree)], stream.main_checkout)
    run_git(["branch", "-D", stream.branch], stream.main_checkout)
