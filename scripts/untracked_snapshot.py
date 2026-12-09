"""Records the untracked files that exist when a role starts, which are not the role's work.

Runs as a SubagentStart hook. For a coder, groundworker or test-writer it writes the paths that
`git ls-files --others --exclude-standard` lists, one per line, to a file named after the agent.
Any other agent, or a project that is not a git repository, gets no snapshot.
"""

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

from role_state import (
    ROLE_AGENT_TYPES,
    UNTRACKED_SNAPSHOT_FOLDER,
    find_agent_state_path,
    find_project_dir,
)

LIST_UNTRACKED_COMMAND: tuple[str, ...] = ("git", "ls-files", "--others", "--exclude-standard")


def _list_untracked_paths(project_dir: Path) -> str | None:
    completed: subprocess.CompletedProcess[str] = subprocess.run(
        LIST_UNTRACKED_COMMAND, cwd=project_dir, capture_output=True, text=True
    )
    return completed.stdout if completed.returncode == 0 else None


def main() -> int:
    hook_input: dict[str, Any] = json.load(sys.stdin)
    if hook_input.get("agent_type") not in ROLE_AGENT_TYPES:
        return 0
    project_dir: Path = find_project_dir(hook_input)
    untracked_listing: str | None = _list_untracked_paths(project_dir)
    if untracked_listing is None:
        return 0
    snapshot_path: Path = find_agent_state_path(UNTRACKED_SNAPSHOT_FOLDER, hook_input["agent_id"])
    snapshot_path.write_text(untracked_listing)
    return 0


if __name__ == "__main__":
    sys.exit(main())
