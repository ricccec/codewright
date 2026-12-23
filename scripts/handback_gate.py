"""Denies a role's report while the project's conformance checker fails in any of its repositories.

Runs as a PreToolUse hook on the SubagentHandback tool, which Claude Code gives a subagent only in
auto mode, and as a SubagentStop hook, which gates the report in every other mode. A role also stops
to wait for a background command, so a stop counts as a report only when its last message holds the
report line.

Reads the hook input on stdin and runs the checker named in the project's config in each repository
the config lists, or in the project alone when it lists none. Prints a decision that refuses the
report on stdout when a run exits non-zero, and nothing, which allows the report, in every other
case.
"""

import json
import os
import re
import subprocess
import sys
from pathlib import Path
from typing import Any

from role_state import (
    CONFIG_RELATIVE_PATH,
    ROLE_AGENT_TYPES,
    find_agent_state_path,
    find_project_dir,
    find_repository_dirs,
    find_untracked_snapshot_path,
    read_project_config,
)

CHECKER_CONFIG_KEY: str = "checker"
MAX_DENIALS_PER_AGENT: int = 5
CHECKER_TIMEOUT_SECONDS: int = 300
MAX_REASON_CHARACTERS: int = 4000
PLUGIN_BIN_DIR: Path = Path(__file__).resolve().parent.parent / "bin"
DENIAL_COUNTER_FOLDER: str = "handback-denials"
UNTRACKED_SNAPSHOT_VARIABLE: str = "CODEWRIGHT_UNTRACKED_AT_START"
PROJECT_CONFIG_VARIABLE: str = "CODEWRIGHT_CONFIG"
STOP_EVENT: str = "SubagentStop"
MODE_WITH_HANDBACK_TOOL: str = "auto"
REPORT_LINE: re.Pattern[str] = re.compile(r"\bREADY [a-z][^\n]{0,60}?\bround \d|\bNOTHING TO PREPARE\b")


def _read_hook_input() -> dict[str, Any]:
    hook_input: dict[str, Any] = json.load(sys.stdin)
    return hook_input


def _delivers_report(hook_input: dict[str, Any]) -> bool:
    if hook_input.get("hook_event_name") != STOP_EVENT:
        return True
    if hook_input.get("permission_mode") == MODE_WITH_HANDBACK_TOOL:
        return False
    last_message: str = hook_input.get("last_assistant_message") or ""
    return REPORT_LINE.search(last_message) is not None


def _build_checker_environment(project_dir: Path, agent_id: str, repository_dir: Path) -> dict[str, str]:
    search_path: str = os.pathsep.join([str(PLUGIN_BIN_DIR), os.environ.get("PATH", "")])
    environment: dict[str, str] = {
        **os.environ,
        "PATH": search_path,
        PROJECT_CONFIG_VARIABLE: str(project_dir / CONFIG_RELATIVE_PATH),
    }
    snapshot_path: Path = find_untracked_snapshot_path(agent_id, repository_dir)
    if snapshot_path.is_file():
        environment[UNTRACKED_SNAPSHOT_VARIABLE] = str(snapshot_path)
    return environment


def _run_checker(command: str, repository_dir: Path, environment: dict[str, str]) -> tuple[bool, str]:
    if not repository_dir.is_dir():
        return False, f"The repository {repository_dir} named in {CONFIG_RELATIVE_PATH} does not exist."
    try:
        completed: subprocess.CompletedProcess[str] = subprocess.run(
            command,
            shell=True,
            cwd=repository_dir,
            capture_output=True,
            text=True,
            env=environment,
            timeout=CHECKER_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired:
        return False, f"The checker did not finish within {CHECKER_TIMEOUT_SECONDS} seconds."
    return completed.returncode == 0, completed.stdout + completed.stderr


def _collect_checker_failures(
    command: str, project_dir: Path, agent_id: str, repository_dirs: list[Path]
) -> list[tuple[Path, str]]:
    failures: list[tuple[Path, str]] = []
    for repository_dir in repository_dirs:
        environment: dict[str, str] = _build_checker_environment(project_dir, agent_id, repository_dir)
        checker_passed, checker_output = _run_checker(command, repository_dir, environment)
        if not checker_passed:
            failures.append((repository_dir, checker_output))
    return failures


def _join_checker_failures(failures: list[tuple[Path, str]], repository_count: int) -> str:
    if repository_count == 1:
        return failures[0][1]
    sections: list[str] = [f"## {repository_dir}\n{output}" for repository_dir, output in failures]
    return "\n".join(sections)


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


def _build_denial(event_name: str | None, reason: str) -> dict[str, Any]:
    if event_name == STOP_EVENT:
        return {"decision": "block", "reason": reason}
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }
    }


def main() -> int:
    hook_input: dict[str, Any] = _read_hook_input()
    if hook_input.get("agent_type") not in ROLE_AGENT_TYPES:
        return 0
    if not _delivers_report(hook_input):
        return 0
    project_dir: Path = find_project_dir(hook_input)
    config: dict[str, Any] = read_project_config(project_dir)
    checker_command: str | None = config.get(CHECKER_CONFIG_KEY)
    if checker_command is None:
        return 0
    agent_id: str = hook_input["agent_id"]
    denials_so_far: int = _count_denials(agent_id)
    if denials_so_far >= MAX_DENIALS_PER_AGENT:
        return 0
    repository_dirs: list[Path] = find_repository_dirs(project_dir, config)
    failures: list[tuple[Path, str]] = _collect_checker_failures(
        checker_command, project_dir, agent_id, repository_dirs
    )
    if not failures:
        return 0
    checker_output: str = _join_checker_failures(failures, len(repository_dirs))
    _record_denial(agent_id, denials_so_far)
    reason: str = _build_denial_reason(checker_output, denials_so_far)
    denial: dict[str, Any] = _build_denial(hook_input.get("hook_event_name"), reason)
    print(json.dumps(denial))
    return 0


if __name__ == "__main__":
    sys.exit(main())
