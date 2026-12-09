"""Denies a role's report while the project's conformance checker fails.

Runs as a PreToolUse hook on the SubagentHandback tool. Reads the hook input on stdin and prints a
deny decision on stdout when the checker named in the project's config exits non-zero. Prints
nothing, which allows the report, in every other case.
"""

import json
import os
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

CONFIG_RELATIVE_PATH: Path = Path(".claude") / "codewright.json"
CHECKER_CONFIG_KEY: str = "checker"
MAX_DENIALS_PER_AGENT: int = 5
CHECKER_TIMEOUT_SECONDS: int = 300
MAX_REASON_CHARACTERS: int = 4000
PLUGIN_BIN_DIR: Path = Path(__file__).resolve().parent.parent / "bin"
DENIAL_COUNTER_FOLDER: str = "handback-denials"
UNTRACKED_SNAPSHOT_VARIABLE: str = "CODEWRIGHT_UNTRACKED_AT_START"


def _read_hook_input() -> dict[str, Any]:
    hook_input: dict[str, Any] = json.load(sys.stdin)
    return hook_input


def _find_checker_command(project_dir: Path) -> str | None:
    config_path: Path = project_dir / CONFIG_RELATIVE_PATH
    if not config_path.is_file():
        return None
    config: dict[str, Any] = json.loads(config_path.read_text())
    checker_command: str | None = config.get(CHECKER_CONFIG_KEY)
    return checker_command


def _build_checker_environment(agent_id: str) -> dict[str, str]:
    search_path: str = os.pathsep.join([str(PLUGIN_BIN_DIR), os.environ.get("PATH", "")])
    environment: dict[str, str] = {**os.environ, "PATH": search_path}
    snapshot_path: Path = find_agent_state_path(UNTRACKED_SNAPSHOT_FOLDER, agent_id)
    if snapshot_path.is_file():
        environment[UNTRACKED_SNAPSHOT_VARIABLE] = str(snapshot_path)
    return environment


def _run_checker(command: str, project_dir: Path, agent_id: str) -> tuple[bool, str]:
    environment: dict[str, str] = _build_checker_environment(agent_id)
    try:
        completed: subprocess.CompletedProcess[str] = subprocess.run(
            command,
            shell=True,
            cwd=project_dir,
            capture_output=True,
            text=True,
            env=environment,
            timeout=CHECKER_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired:
        return False, f"The checker did not finish within {CHECKER_TIMEOUT_SECONDS} seconds."
    return completed.returncode == 0, completed.stdout + completed.stderr


def _denial_counter_path(agent_id: str) -> Path:
    return find_agent_state_path(DENIAL_COUNTER_FOLDER, agent_id)


def _count_denials(agent_id: str) -> int:
    counter_path: Path = _denial_counter_path(agent_id)
    return int(counter_path.read_text()) if counter_path.exists() else 0


def _record_denial(agent_id: str, denials_so_far: int) -> None:
    _denial_counter_path(agent_id).write_text(str(denials_so_far + 1))


def _build_denial_reason(checker_output: str, denials_so_far: int) -> str:
    attempt: int = denials_so_far + 1
    heading: str = (
        f"The conformance checker failed (report attempt {attempt} of {MAX_DENIALS_PER_AGENT}). "
        "Fix these findings, then submit your report again:\n"
    )
    return heading + checker_output[:MAX_REASON_CHARACTERS]


def _print_denial(reason: str) -> None:
    decision: dict[str, Any] = {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }
    }
    print(json.dumps(decision))


def main() -> int:
    hook_input: dict[str, Any] = _read_hook_input()
    if hook_input.get("agent_type") not in ROLE_AGENT_TYPES:
        return 0
    project_dir: Path = find_project_dir(hook_input)
    checker_command: str | None = _find_checker_command(project_dir)
    if checker_command is None:
        return 0
    agent_id: str = hook_input["agent_id"]
    denials_so_far: int = _count_denials(agent_id)
    if denials_so_far >= MAX_DENIALS_PER_AGENT:
        return 0
    checker_passed, checker_output = _run_checker(checker_command, project_dir, agent_id)
    if checker_passed:
        return 0
    _record_denial(agent_id, denials_so_far)
    _print_denial(_build_denial_reason(checker_output, denials_so_far))
    return 0


if __name__ == "__main__":
    sys.exit(main())
