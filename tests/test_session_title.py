import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

TITLE_SCRIPT: Path = Path(__file__).parent.parent / "scripts" / "session_title.py"


def _run_hook(project_dir: Path, hook_input: dict[str, str]) -> subprocess.CompletedProcess[str]:
    environment: dict[str, str] = {**os.environ, "CLAUDE_PROJECT_DIR": str(project_dir), "PYTHONDONTWRITEBYTECODE": "1"}
    hook_input_text: str = json.dumps({"cwd": str(project_dir), "hook_event_name": "SessionStart", **hook_input})
    return subprocess.run(
        [sys.executable, str(TITLE_SCRIPT)],
        input=hook_input_text,
        capture_output=True,
        text=True,
        env=environment,
        check=True,
    )


@pytest.fixture
def project_dir(tmp_path: Path) -> Path:
    project: Path = tmp_path / "polished-map-macos"
    project.mkdir()
    return project


def test_a_codewright_lead_session_is_titled_after_the_lead_and_the_repository(project_dir: Path) -> None:
    completed: subprocess.CompletedProcess[str] = _run_hook(project_dir, {"agent_type": "codewright:refactor"})
    hook_output: dict[str, Any] = json.loads(completed.stdout)
    assert hook_output["hookSpecificOutput"] == {
        "hookEventName": "SessionStart",
        "sessionTitle": "codewright refactor · polished-map-macos",
    }


def test_a_codewright_lead_session_sets_the_terminal_tab_to_its_title(project_dir: Path) -> None:
    completed: subprocess.CompletedProcess[str] = _run_hook(project_dir, {"agent_type": "codewright:arch"})
    hook_output: dict[str, Any] = json.loads(completed.stdout)
    assert hook_output["terminalSequence"] == "\x1b]0;codewright arch · polished-map-macos\x07"


def test_a_session_of_another_agent_gets_no_title(project_dir: Path) -> None:
    completed: subprocess.CompletedProcess[str] = _run_hook(project_dir, {"agent_type": "reviewer"})
    assert completed.stdout == ""


def test_a_session_without_an_agent_gets_no_title(project_dir: Path) -> None:
    completed: subprocess.CompletedProcess[str] = _run_hook(project_dir, {})
    assert completed.stdout == ""
