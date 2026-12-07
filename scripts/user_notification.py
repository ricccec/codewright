"""Runs the project's `notify` command when Claude Code needs the user's input.

Runs as a Notification hook. The command comes from the project's `.claude/codewright.json` and
gets the notification's text in the CODEWRIGHT_NOTIFICATION environment variable. A project
without the key gets no notification, and a failing command never fails the hook.
"""

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

CONFIG_RELATIVE_PATH: Path = Path(".claude") / "codewright.json"
NOTIFY_CONFIG_KEY: str = "notify"
MESSAGE_ENVIRONMENT_VARIABLE: str = "CODEWRIGHT_NOTIFICATION"
NOTIFY_TIMEOUT_SECONDS: int = 30


def _find_notify_command(project_dir: Path) -> str | None:
    config_path: Path = project_dir / CONFIG_RELATIVE_PATH
    if not config_path.is_file():
        return None
    config: dict[str, Any] = json.loads(config_path.read_text())
    notify_command: str | None = config.get(NOTIFY_CONFIG_KEY)
    return notify_command


def _run_notify_command(command: str, project_dir: Path, message: str) -> None:
    environment: dict[str, str] = {**os.environ, MESSAGE_ENVIRONMENT_VARIABLE: message}
    try:
        subprocess.run(
            command,
            shell=True,
            cwd=project_dir,
            env=environment,
            capture_output=True,
            timeout=NOTIFY_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired:
        return


def main() -> int:
    hook_input: dict[str, Any] = json.load(sys.stdin)
    project_dir: Path = Path(os.environ.get("CLAUDE_PROJECT_DIR") or hook_input["cwd"])
    notify_command: str | None = _find_notify_command(project_dir)
    if notify_command is not None:
        _run_notify_command(notify_command, project_dir, hook_input.get("message", ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
