"""The roles the hooks act on, the project and repositories they run in, and the per-agent state."""

import hashlib
import json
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
CONFIG_RELATIVE_PATH: Path = Path(".claude") / "codewright.json"
REPOSITORIES_CONFIG_KEY: str = "repositories"
UNTRACKED_SNAPSHOT_FOLDER: str = "untracked-at-start"
REPOSITORY_KEY_LENGTH: int = 16


def find_project_dir(hook_input: dict[str, Any]) -> Path:
    from_environment: str | None = os.environ.get("CLAUDE_PROJECT_DIR")
    return Path(from_environment or hook_input["cwd"])


def read_project_config(project_dir: Path) -> dict[str, Any]:
    config_path: Path = project_dir / CONFIG_RELATIVE_PATH
    if not config_path.is_file():
        return {}
    config: dict[str, Any] = json.loads(config_path.read_text())
    return config


def find_repository_dirs(project_dir: Path, config: dict[str, Any]) -> list[Path]:
    listed: list[str] = config.get(REPOSITORIES_CONFIG_KEY) or ["."]
    return [(project_dir / entry).resolve() for entry in listed]


def find_agent_state_path(folder_name: str, agent_id: str) -> Path:
    state_root: str = os.environ.get("CLAUDE_PLUGIN_DATA") or tempfile.gettempdir()
    state_dir: Path = Path(state_root) / folder_name
    state_dir.mkdir(parents=True, exist_ok=True)
    return state_dir / agent_id


def find_untracked_snapshot_path(agent_id: str, repository_dir: Path) -> Path:
    agent_dir: Path = find_agent_state_path(UNTRACKED_SNAPSHOT_FOLDER, agent_id)
    agent_dir.mkdir(exist_ok=True)
    repository_key: str = hashlib.sha256(str(repository_dir).encode()).hexdigest()
    return agent_dir / repository_key[:REPOSITORY_KEY_LENGTH]
