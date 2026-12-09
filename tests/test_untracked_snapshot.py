import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

SNAPSHOT_SCRIPT: Path = Path(__file__).parent.parent / "scripts" / "untracked_snapshot.py"


def _run_snapshot_hook(project_dir: Path, state_dir: Path, agent_type: str) -> None:
    hook_input: dict[str, str] = {
        "agent_type": agent_type,
        "agent_id": "agent-1",
        "cwd": str(project_dir),
    }
    hook_input_text: str = json.dumps(hook_input)
    environment: dict[str, str] = {
        **os.environ,
        "CLAUDE_PROJECT_DIR": str(project_dir),
        "CLAUDE_PLUGIN_DATA": str(state_dir),
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    subprocess.run(
        [sys.executable, str(SNAPSHOT_SCRIPT)],
        input=hook_input_text,
        capture_output=True,
        text=True,
        env=environment,
        check=True,
    )


@pytest.fixture
def project_dir(tmp_path: Path) -> Path:
    project: Path = tmp_path / "project"
    project.mkdir()
    return project


@pytest.fixture
def state_dir(tmp_path: Path) -> Path:
    return tmp_path / "state"


def _read_snapshots(state_dir: Path) -> list[list[str]]:
    agent_dir: Path = state_dir / "untracked-at-start" / "agent-1"
    if not agent_dir.is_dir():
        return []
    return sorted(snapshot.read_text().splitlines() for snapshot in agent_dir.iterdir())


def _init_repository(repository_dir: Path, untracked_file: str) -> None:
    repository_dir.mkdir(exist_ok=True)
    subprocess.run(["git", "init", "-q"], cwd=repository_dir, check=True)
    (repository_dir / untracked_file).write_text("")


def test_a_role_gets_a_snapshot_of_the_untracked_files_but_not_the_ignored_ones(
    project_dir: Path, state_dir: Path
) -> None:
    subprocess.run(["git", "init", "-q"], cwd=project_dir, check=True)
    (project_dir / ".gitignore").write_text("build/\n")
    (project_dir / "build").mkdir()
    (project_dir / "build" / "out.o").write_text("")
    (project_dir / "informative").mkdir()
    (project_dir / "informative" / "adr_mapping.xlsx").write_text("")
    _run_snapshot_hook(project_dir, state_dir, "codewright:coder")
    assert _read_snapshots(state_dir) == [[".gitignore", "informative/adr_mapping.xlsx"]]


def test_a_role_gets_one_snapshot_per_repository_the_config_lists(
    project_dir: Path, state_dir: Path, tmp_path: Path
) -> None:
    _init_repository(project_dir, "hub_notes.txt")
    _init_repository(tmp_path / "sibling", "sibling_notes.txt")
    (project_dir / ".claude").mkdir()
    config: dict[str, list[str]] = {"repositories": [".", "../sibling"]}
    (project_dir / ".claude" / "codewright.json").write_text(json.dumps(config))
    _run_snapshot_hook(project_dir, state_dir, "codewright:coder")
    assert _read_snapshots(state_dir) == [[".claude/codewright.json", "hub_notes.txt"], ["sibling_notes.txt"]]


def test_an_agent_that_is_not_a_role_gets_no_snapshot(project_dir: Path, state_dir: Path) -> None:
    subprocess.run(["git", "init", "-q"], cwd=project_dir, check=True)
    _run_snapshot_hook(project_dir, state_dir, "general-purpose")
    assert _read_snapshots(state_dir) == []


def test_a_project_outside_git_gets_no_snapshot(project_dir: Path, state_dir: Path) -> None:
    _run_snapshot_hook(project_dir, state_dir, "codewright:test-writer")
    assert _read_snapshots(state_dir) == []
