import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

GATE_SCRIPT: Path = Path(__file__).parent.parent / "scripts" / "handback_gate.py"
CODER: str = "codewright:coder"


def _write_checker_config(project_dir: Path, checker_command: str) -> None:
    config_dir: Path = project_dir / ".claude"
    config_dir.mkdir()
    (config_dir / "codewright.json").write_text(json.dumps({"checker": checker_command}))


def _run_gate(project_dir: Path, state_dir: Path, agent_type: str, agent_id: str = "agent-1") -> str:
    hook_input: dict[str, str] = {"agent_type": agent_type, "agent_id": agent_id, "cwd": str(project_dir)}
    environment: dict[str, str] = {
        **os.environ,
        "CLAUDE_PROJECT_DIR": str(project_dir),
        "CLAUDE_PLUGIN_DATA": str(state_dir),
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    completed: subprocess.CompletedProcess[str] = subprocess.run(
        [sys.executable, str(GATE_SCRIPT)],
        input=json.dumps(hook_input),
        capture_output=True,
        text=True,
        env=environment,
        check=True,
    )
    return completed.stdout


@pytest.fixture
def project_dir(tmp_path: Path) -> Path:
    project: Path = tmp_path / "project"
    project.mkdir()
    return project


@pytest.fixture
def state_dir(tmp_path: Path) -> Path:
    return tmp_path / "state"


def test_report_passes_when_the_agent_is_not_one_of_the_roles(project_dir: Path, state_dir: Path) -> None:
    _write_checker_config(project_dir, "exit 1")
    assert _run_gate(project_dir, state_dir, "general-purpose") == ""


def test_report_passes_when_the_project_has_no_checker_config(project_dir: Path, state_dir: Path) -> None:
    assert _run_gate(project_dir, state_dir, CODER) == ""


def test_report_passes_when_the_checker_succeeds(project_dir: Path, state_dir: Path) -> None:
    _write_checker_config(project_dir, "echo all good")
    assert _run_gate(project_dir, state_dir, CODER) == ""


def test_report_is_denied_with_the_checker_output_when_the_checker_fails(
    project_dir: Path, state_dir: Path
) -> None:
    _write_checker_config(project_dir, "echo 'src/a.py:3 function too long'; exit 1")
    gate_output: str = _run_gate(project_dir, state_dir, CODER)
    decision: dict[str, dict[str, str]] = json.loads(gate_output)
    assert decision["hookSpecificOutput"]["permissionDecision"] == "deny"
    assert "src/a.py:3 function too long" in decision["hookSpecificOutput"]["permissionDecisionReason"]


def test_report_passes_after_the_denial_limit_so_a_role_is_never_stuck(
    project_dir: Path, state_dir: Path
) -> None:
    _write_checker_config(project_dir, "exit 1")
    denied_outputs: list[str] = [_run_gate(project_dir, state_dir, CODER) for _ in range(5)]
    assert all(output != "" for output in denied_outputs)
    assert _run_gate(project_dir, state_dir, CODER) == ""


def test_the_denial_limit_counts_each_agent_separately(project_dir: Path, state_dir: Path) -> None:
    _write_checker_config(project_dir, "exit 1")
    for _ in range(5):
        _run_gate(project_dir, state_dir, CODER, agent_id="agent-1")
    assert _run_gate(project_dir, state_dir, CODER, agent_id="agent-2") != ""


def test_the_checker_can_name_a_command_from_the_plugin_bin_folder(project_dir: Path, state_dir: Path) -> None:
    subprocess.run(["git", "init", "-q"], cwd=project_dir, check=True)
    (project_dir / "scratch.py").write_text("x = 1\n")
    _write_checker_config(project_dir, "codewright-check --range HEAD..HEAD --working-tree")
    subprocess.run(["git", "commit", "-q", "--allow-empty", "-m", "feat(x): start"], cwd=project_dir, check=True)
    gate_output: str = _run_gate(project_dir, state_dir, CODER)
    decision: dict[str, dict[str, str]] = json.loads(gate_output)
    assert "scratch.py" in decision["hookSpecificOutput"]["permissionDecisionReason"]


def test_the_checker_skips_the_untracked_files_in_the_role_snapshot(project_dir: Path, state_dir: Path) -> None:
    subprocess.run(["git", "init", "-q"], cwd=project_dir, check=True)
    (project_dir / "adr_mapping.xlsx").write_text("")
    _write_checker_config(project_dir, "codewright-check --range HEAD..HEAD --working-tree")
    subprocess.run(["git", "commit", "-q", "--allow-empty", "-m", "feat(x): start"], cwd=project_dir, check=True)
    snapshot_dir: Path = state_dir / "untracked-at-start"
    snapshot_dir.mkdir(parents=True)
    (snapshot_dir / "agent-1").write_text("adr_mapping.xlsx\n")
    assert _run_gate(project_dir, state_dir, CODER) == ""
