"""Runs the project's `notify` command when the user's input is needed.

With a message as its argument, it sends that message. Without one, it runs as a Notification hook
and sends the notification's text. The command comes from the nearest `.claude/codewright.json`
and gets the message in the CODEWRIGHT_NOTIFICATION environment variable. A failing command never
fails the run.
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


def _find_project_dir(start_dir: Path) -> Path | None:
    candidates: list[Path] = [start_dir, *start_dir.parents]
    return next((candidate for candidate in candidates if (candidate / CONFIG_RELATIVE_PATH).is_file()), None)


def _find_notify_command(project_dir: Path) -> str | None:
    config: dict[str, Any] = json.loads((project_dir / CONFIG_RELATIVE_PATH).read_text())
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


def _notify_user(start_dir: Path, message: str) -> bool:
    project_dir: Path | None = _find_project_dir(start_dir)
    if project_dir is None:
        return False
    notify_command: str | None = _find_notify_command(project_dir)
    if notify_command is None:
        return False
    _run_notify_command(notify_command, project_dir, message)
    return True


def main(arguments: list[str]) -> int:
    if arguments:
        message: str = " ".join(arguments)
        if not _notify_user(Path.cwd(), message):
            print("codewright-notify: no `notify` command is configured, so nothing was sent")
        return 0
    hook_input: dict[str, Any] = json.load(sys.stdin)
    start_dir: Path = Path(os.environ.get("CLAUDE_PROJECT_DIR") or hook_input["cwd"])
    _notify_user(start_dir, hook_input.get("message", ""))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
