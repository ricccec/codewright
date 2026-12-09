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


@pytest.fixture
def snapshot_path(state_dir: Path) -> Path:
    return state_dir / "untracked-at-start" / "agent-1"


def test_a_role_gets_a_snapshot_of_the_untracked_files_but_not_the_ignored_ones(
    project_dir: Path, state_dir: Path, snapshot_path: Path
) -> None:
    subprocess.run(["git", "init", "-q"], cwd=project_dir, check=True)
    (project_dir / ".gitignore").write_text("build/\n")
    (project_dir / "build").mkdir()
    (project_dir / "build" / "out.o").write_text("")
    (project_dir / "informative").mkdir()
    (project_dir / "informative" / "adr_mapping.xlsx").write_text("")
    _run_snapshot_hook(project_dir, state_dir, "codewright:coder")
    assert snapshot_path.read_text().splitlines() == [".gitignore", "informative/adr_mapping.xlsx"]


def test_an_agent_that_is_not_a_role_gets_no_snapshot(
    project_dir: Path, state_dir: Path, snapshot_path: Path
) -> None:
    subprocess.run(["git", "init", "-q"], cwd=project_dir, check=True)
    _run_snapshot_hook(project_dir, state_dir, "general-purpose")
    assert not snapshot_path.exists()


def test_a_project_outside_git_gets_no_snapshot(
    project_dir: Path, state_dir: Path, snapshot_path: Path
) -> None:
    _run_snapshot_hook(project_dir, state_dir, "codewright:test-writer")
    assert not snapshot_path.exists()
