import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from codewright_tools.streams.__main__ import main
from tests.streams.conftest import write_config, write_file

SCRIPTS_DIR: Path = Path(__file__).parents[2] / "scripts"
FAIL_ON_BROKEN_FILE = "test ! -e backend/broken.txt || { echo found broken.txt; exit 1; }"
STREAM_REPORT = "READY build 1 round 1: /plans/milestone-04-change-1-build-report.md"
OTHER_REPORT = "READY build 1 round 1: /plans/milestone-07-change-1-build-report.md"


def run_hook(script: str, repo: Path, message: str = "", stop_event: bool = False) -> str:
    event: dict[str, object] = (
        {"hook_event_name": "SubagentStop", "permission_mode": "default", "last_assistant_message": message}
        if stop_event
        else {"hook_event_name": "PreToolUse", "tool_input": {"message": message}}
    )
    hook_input: str = json.dumps({"agent_type": "codewright:coder", "agent_id": "a1", "cwd": str(repo), **event})
    state_dir: Path = repo.parent / "state"
    environment: dict[str, str] = {**os.environ, "CLAUDE_PROJECT_DIR": str(repo), "CLAUDE_PLUGIN_DATA": str(state_dir)}
    return subprocess.run(
        [sys.executable, str(SCRIPTS_DIR / script)],
        input=hook_input,
        capture_output=True,
        text=True,
        env=environment,
        check=True,
    ).stdout


@pytest.fixture
def worktree(repo: Path) -> Path:
    write_config(repo, checker=FAIL_ON_BROKEN_FILE)
    assert main(["open", "4", "--touches", "backend"]) == 0
    return repo / ".claude/worktrees/milestone-04"


@pytest.mark.parametrize("stop_event", [True, False])
def test_a_stream_report_is_checked_in_the_stream(repo: Path, worktree: Path, stop_event: bool) -> None:
    write_file(repo, "backend/broken.txt", "")
    assert run_hook("handback_gate.py", repo, STREAM_REPORT, stop_event) == ""
    write_file(worktree, "backend/broken.txt", "")
    assert "found broken.txt" in run_hook("handback_gate.py", repo, STREAM_REPORT, stop_event)


def test_a_report_on_a_milestone_without_a_stream_is_checked_in_the_main_checkout(repo: Path, worktree: Path) -> None:
    write_file(worktree, "backend/broken.txt", "")
    assert run_hook("handback_gate.py", repo, OTHER_REPORT) == ""
    write_file(repo, "backend/broken.txt", "")
    assert "found broken.txt" in run_hook("handback_gate.py", repo, OTHER_REPORT)


def test_a_report_on_a_milestone_with_a_letter_is_not_taken_for_the_one_without(repo: Path, worktree: Path) -> None:
    assert main(["open", "4b", "--touches", "frontend"]) == 0
    write_file(repo / ".claude/worktrees/milestone-04b", "backend/api.txt", "changed\n")
    assert run_hook("handback_gate.py", repo, STREAM_REPORT) == ""
    lettered_report: str = STREAM_REPORT.replace("milestone-04", "milestone-04b")
    assert "outside what the stream touches" in run_hook("handback_gate.py", repo, lettered_report)


def test_a_report_that_names_no_milestone_is_refused_while_a_stream_is_open(repo: Path, worktree: Path) -> None:
    assert "which milestone" in run_hook("handback_gate.py", repo, "READY build 1 round 1")
    assert main(["close", "4"]) == 0
    assert run_hook("handback_gate.py", repo, "READY build 1 round 1") == ""


def test_a_report_is_refused_when_the_stream_changed_a_file_outside_what_it_touches(repo: Path, worktree: Path) -> None:
    write_file(worktree, "frontend/page.txt", "changed\n")
    denial: str = run_hook("handback_gate.py", repo, STREAM_REPORT)
    assert "- frontend/page.txt" in denial
    assert "HOLD" in denial


def test_the_snapshot_covers_the_open_streams(repo: Path, worktree: Path) -> None:
    write_file(worktree, "backend/untracked.txt", "")
    run_hook("untracked_snapshot.py", repo)
    snapshots: list[str] = [path.read_text() for path in (repo.parent / "state/untracked-at-start/a1").iterdir()]
    assert "backend/untracked.txt\n" in snapshots
