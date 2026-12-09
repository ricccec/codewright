"""The roles the hooks act on, the project they run in, and where the hooks keep state per agent."""

import os
import tempfile
from pathlib import Path
from typing import Any

ROLE_AGENT_TYPES: frozenset[str] = frozenset(
    {
        "codewright:coder",
        "codewright:groundworker",
        "codewright:test-writer",
    }
)
UNTRACKED_SNAPSHOT_FOLDER: str = "untracked-at-start"


def find_project_dir(hook_input: dict[str, Any]) -> Path:
    from_environment: str | None = os.environ.get("CLAUDE_PROJECT_DIR")
    return Path(from_environment or hook_input["cwd"])


def find_agent_state_path(folder_name: str, agent_id: str) -> Path:
    state_root: str = os.environ.get("CLAUDE_PLUGIN_DATA") or tempfile.gettempdir()
    state_dir: Path = Path(state_root) / folder_name
    state_dir.mkdir(parents=True, exist_ok=True)
    return state_dir / agent_id
