import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

NOTIFY_SCRIPT: Path = Path(__file__).parent.parent / "scripts" / "user_notification.py"


def _write_config(project_dir: Path, config: dict[str, str]) -> None:
    config_dir: Path = project_dir / ".claude"
    config_dir.mkdir()
    config_text: str = json.dumps(config)
    (config_dir / "codewright.json").write_text(config_text)


def _run_hook(project_dir: Path) -> subprocess.CompletedProcess[str]:
    hook_input: dict[str, str] = {"cwd": str(project_dir), "message": "Claude needs your permission"}
    environment: dict[str, str] = {**os.environ, "CLAUDE_PROJECT_DIR": str(project_dir), "PYTHONDONTWRITEBYTECODE": "1"}
    hook_input_text: str = json.dumps(hook_input)
    return subprocess.run(
        [sys.executable, str(NOTIFY_SCRIPT)],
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


def test_the_configured_notify_command_runs_with_the_message(project_dir: Path) -> None:
    marker: Path = project_dir / "notified.txt"
    _write_config(project_dir, {"notify": f'printf "%s" "$CODEWRIGHT_NOTIFICATION" > {marker}'})
    _run_hook(project_dir)
    assert marker.read_text() == "Claude needs your permission"


def test_nothing_runs_when_the_project_sets_no_notify_command(project_dir: Path) -> None:
    _write_config(project_dir, {"checker": "true"})
    completed: subprocess.CompletedProcess[str] = _run_hook(project_dir)
    assert completed.stdout == ""


def test_nothing_runs_when_the_project_has_no_config(project_dir: Path) -> None:
    completed: subprocess.CompletedProcess[str] = _run_hook(project_dir)
    assert completed.stdout == ""


def test_a_failing_notify_command_never_fails_the_hook(project_dir: Path) -> None:
    _write_config(project_dir, {"notify": "exit 3"})
    completed: subprocess.CompletedProcess[str] = _run_hook(project_dir)
    assert completed.returncode == 0
