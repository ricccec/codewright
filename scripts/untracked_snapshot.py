"""Records the untracked files that exist when a role starts, which are not the role's work.

Runs as a SubagentStart hook. For a coder, groundworker or test-writer it writes, for each of the
project's repositories and open streams, the paths that `git ls-files --others --exclude-standard` lists there, one
per line, to a file named after the agent and the repository. Any other agent, or a repository
that is not a git repository, gets no snapshot.
"""

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

from reported_stream import find_open_streams
from role_state import (
    ROLE_AGENT_TYPES,
    find_project_dir,
    find_repository_dirs,
    find_untracked_snapshot_path,
    read_project_config,
)

LIST_UNTRACKED_COMMAND: tuple[str, ...] = ("git", "ls-files", "--others", "--exclude-standard")


def _list_untracked_paths(repository_dir: Path) -> str | None:
    if not repository_dir.is_dir():
        return None
    completed: subprocess.CompletedProcess[str] = subprocess.run(
        LIST_UNTRACKED_COMMAND, cwd=repository_dir, capture_output=True, text=True
    )
    return completed.stdout if completed.returncode == 0 else None


def _write_untracked_snapshot(agent_id: str, repository_dir: Path) -> None:
    untracked_listing: str | None = _list_untracked_paths(repository_dir)
    if untracked_listing is None:
        return
    snapshot_path: Path = find_untracked_snapshot_path(agent_id, repository_dir)
    snapshot_path.write_text(untracked_listing)


def main() -> int:
    hook_input: dict[str, Any] = json.load(sys.stdin)
    if hook_input.get("agent_type") not in ROLE_AGENT_TYPES:
        return 0
    project_dir: Path = find_project_dir(hook_input)
    config: dict[str, Any] = read_project_config(project_dir)
    stream_dirs: list[Path] = [stream.worktree for stream in find_open_streams(project_dir)]
    for repository_dir in [*find_repository_dirs(project_dir, config), *stream_dirs]:
        _write_untracked_snapshot(hook_input["agent_id"], repository_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main())
