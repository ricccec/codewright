import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPTS_DIR: Path = Path(__file__).parent.parent / "scripts"
GATE_SCRIPT: Path = SCRIPTS_DIR / "handback_gate.py"
SNAPSHOT_SCRIPT: Path = SCRIPTS_DIR / "untracked_snapshot.py"
CODER: str = "codewright:coder"
CHECK_COMMAND: str = "codewright-check --range HEAD..HEAD --working-tree"


def _write_checker_config(project_dir: Path, checker_command: str, repositories: list[str] | None = None) -> None:
    config_dir: Path = project_dir / ".claude"
    config_dir.mkdir()
    config: dict[str, object] = {"checker": checker_command}
    if repositories is not None:
        config["repositories"] = repositories
    (config_dir / "codewright.json").write_text(json.dumps(config))


def _run_hook(
    script: Path, project_dir: Path, state_dir: Path, agent_type: str, agent_id: str, **event_fields: str
) -> str:
    hook_input: dict[str, str] = {
        "agent_type": agent_type,
        "agent_id": agent_id,
        "cwd": str(project_dir),
        **event_fields,
    }
    hook_input_text: str = json.dumps(hook_input)
    environment: dict[str, str] = {
        **os.environ,
        "CLAUDE_PROJECT_DIR": str(project_dir),
        "CLAUDE_PLUGIN_DATA": str(state_dir),
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    completed: subprocess.CompletedProcess[str] = subprocess.run(
        [sys.executable, str(script)],
        input=hook_input_text,
        capture_output=True,
        text=True,
        env=environment,
        check=True,
    )
    return completed.stdout


def _run_gate(project_dir: Path, state_dir: Path, agent_type: str, agent_id: str = "agent-1") -> str:
    return _run_hook(GATE_SCRIPT, project_dir, state_dir, agent_type, agent_id)


def _run_gate_on_stop(
    project_dir: Path,
    state_dir: Path,
    permission_mode: str = "default",
    agent_type: str = CODER,
    last_message: str = "READY build 1 round 1: report.md",
) -> str:
    return _run_hook(
        GATE_SCRIPT,
        project_dir,
        state_dir,
        agent_type,
        "agent-1",
        hook_event_name="SubagentStop",
        permission_mode=permission_mode,
        last_assistant_message=last_message,
    )


def _run_gate_expecting_denial(project_dir: Path, state_dir: Path) -> str:
    gate_output: str = _run_gate(project_dir, state_dir, CODER)
    decision: dict[str, dict[str, str]] = json.loads(gate_output)
    assert decision["hookSpecificOutput"]["permissionDecision"] == "deny"
    return decision["hookSpecificOutput"]["permissionDecisionReason"]


def _init_repository_with_a_commit(repository_dir: Path) -> None:
    repository_dir.mkdir(exist_ok=True)
    subprocess.run(["git", "init", "-q"], cwd=repository_dir, check=True)
    subprocess.run(["git", "commit", "-q", "--allow-empty", "-m", "feat(x): start"], cwd=repository_dir, check=True)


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
    _write_checker_config(project_dir, CHECK_COMMAND)
    subprocess.run(["git", "commit", "-q", "--allow-empty", "-m", "feat(x): start"], cwd=project_dir, check=True)
    assert "scratch.py" in _run_gate_expecting_denial(project_dir, state_dir)


def test_the_checker_skips_the_untracked_files_in_the_role_snapshot(project_dir: Path, state_dir: Path) -> None:
    _init_repository_with_a_commit(project_dir)
    _write_checker_config(project_dir, CHECK_COMMAND)
    subprocess.run(["git", "add", ".claude"], cwd=project_dir, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "build(config): add the codewright config"], cwd=project_dir, check=True)
    (project_dir / "adr_mapping.xlsx").write_text("")
    _run_hook(SNAPSHOT_SCRIPT, project_dir, state_dir, CODER, "agent-1")
    assert _run_gate(project_dir, state_dir, CODER) == ""


def test_the_checker_runs_in_every_listed_repository_and_names_the_one_that_fails(
    project_dir: Path, state_dir: Path, tmp_path: Path
) -> None:
    sibling_dir: Path = tmp_path / "sibling"
    _init_repository_with_a_commit(project_dir)
    _init_repository_with_a_commit(sibling_dir)
    _write_checker_config(project_dir, "test ! -e broken.txt || { echo found broken.txt; exit 1; }", [".", "../sibling"])
    (sibling_dir / "broken.txt").write_text("")
    reason: str = _run_gate_expecting_denial(project_dir, state_dir)
    assert f"## {sibling_dir.resolve()}\nfound broken.txt" in reason
    assert f"## {project_dir.resolve()}" not in reason


def test_report_passes_when_the_checker_passes_in_every_listed_repository(
    project_dir: Path, state_dir: Path, tmp_path: Path
) -> None:
    _init_repository_with_a_commit(project_dir)
    _init_repository_with_a_commit(tmp_path / "sibling")
    _write_checker_config(project_dir, "test ! -e broken.txt", [".", "../sibling"])
    assert _run_gate(project_dir, state_dir, CODER) == ""


def test_a_listed_repository_that_does_not_exist_denies_the_report(project_dir: Path, state_dir: Path) -> None:
    _write_checker_config(project_dir, "true", [".", "../missing"])
    assert "does not exist" in _run_gate_expecting_denial(project_dir, state_dir)


def test_a_sibling_repository_is_checked_with_the_project_config_and_its_own_snapshot(
    project_dir: Path, state_dir: Path, tmp_path: Path
) -> None:
    sibling_dir: Path = tmp_path / "sibling"
    _init_repository_with_a_commit(project_dir)
    _init_repository_with_a_commit(sibling_dir)
    _write_checker_config(project_dir, CHECK_COMMAND, ["../sibling"])
    config_path: Path = project_dir / ".claude" / "codewright.json"
    config: dict[str, object] = json.loads(config_path.read_text())
    config["checker_disable"] = ["A1"]
    config_text: str = json.dumps(config)
    config_path.write_text(config_text)
    (sibling_dir / "users_notes.xlsx").write_text("")
    _run_hook(SNAPSHOT_SCRIPT, project_dir, state_dir, CODER, "agent-1")
    (sibling_dir / "scratch.py").write_text("x = 1\n")
    reason: str = _run_gate_expecting_denial(project_dir, state_dir)
    assert "scratch.py" in reason
    assert "users_notes.xlsx" not in reason
    assert "disabled by checker_disable" in reason


@pytest.mark.parametrize("permission_mode", ["default", "acceptEdits", "dontAsk", "plan", "bypassPermissions"])
def test_a_stop_outside_auto_mode_is_blocked_with_the_checker_output(
    project_dir: Path, state_dir: Path, permission_mode: str
) -> None:
    _write_checker_config(project_dir, "echo 'src/a.py:3 function too long'; exit 1")
    decision: dict[str, str] = json.loads(_run_gate_on_stop(project_dir, state_dir, permission_mode))
    assert decision["decision"] == "block"
    assert "src/a.py:3 function too long" in decision["reason"]


def test_a_stop_in_auto_mode_is_left_to_the_handback_tool(project_dir: Path, state_dir: Path) -> None:
    _write_checker_config(project_dir, "touch checker-ran; exit 1")
    assert _run_gate_on_stop(project_dir, state_dir, "auto") == ""
    assert not (project_dir / "checker-ran").exists()


def test_a_stop_passes_when_the_checker_succeeds(project_dir: Path, state_dir: Path) -> None:
    _write_checker_config(project_dir, "echo all good")
    assert _run_gate_on_stop(project_dir, state_dir, "default") == ""


def test_a_stop_passes_when_the_agent_is_not_one_of_the_roles(project_dir: Path, state_dir: Path) -> None:
    _write_checker_config(project_dir, "exit 1")
    assert _run_gate_on_stop(project_dir, state_dir, "default", agent_type="codewright:arch") == ""


def test_a_stop_passes_after_the_denial_limit(project_dir: Path, state_dir: Path) -> None:
    _write_checker_config(project_dir, "exit 1")
    blocked_outputs: list[str] = [_run_gate_on_stop(project_dir, state_dir, "default") for _ in range(5)]
    assert all(output != "" for output in blocked_outputs)
    assert _run_gate_on_stop(project_dir, state_dir, "default") == ""


@pytest.mark.parametrize(
    "last_message",
    [
        "I fixed the finding.\n\n**READY prepare-plan 0 round 2**: plan.md",
        "I sent `READY tests 3 round 1` to the lead.",
        "READY build group 2 round 1. Report: report.md",
        "READY plan milestone-04 round 1: plan.md",
        "NOTHING TO PREPARE 0: the seam exists",
    ],
)
def test_a_stop_is_gated_wherever_its_message_holds_the_report_line(
    project_dir: Path, state_dir: Path, last_message: str
) -> None:
    _write_checker_config(project_dir, "exit 1")
    assert _run_gate_on_stop(project_dir, state_dir, last_message=last_message) != ""


@pytest.mark.parametrize("last_message", ["Waiting for the suites; my READY line comes next round.", "HOLD build 1: report.md", ""])
def test_a_stop_that_delivers_no_report_neither_runs_the_checker_nor_counts(
    project_dir: Path, state_dir: Path, last_message: str
) -> None:
    _write_checker_config(project_dir, "touch checker-ran; exit 1")
    for _ in range(5):
        assert _run_gate_on_stop(project_dir, state_dir, last_message=last_message) == ""
    assert not (project_dir / "checker-ran").exists()
    assert _run_gate_on_stop(project_dir, state_dir) != ""
