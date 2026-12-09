"""Names a session launched as a codewright lead after the lead and the repository.

Runs as a SessionStart hook. Claude Code generates no title for a session started with `--agent`;
this hook returns a `sessionTitle` such as "codewright refactor · polished-map-macos", which names
the session in `/resume`, and the same text as an OSC 0 `terminalSequence`, which Claude Code writes
to the terminal tab. A session that is not a codewright agent gets nothing.

Measured on 2.1.340: `sessionTitle` alone leaves the tab unchanged. A terminal that labels tabs by
process name shows the binary's version instead of either; VS Code needs
`"terminal.integrated.tabs.title": "${sequence}${separator}${process}"` to show the sequence.
"""

import json
import os
import sys
from pathlib import Path
from typing import Any

PLUGIN_AGENT_PREFIX: str = "codewright:"
TITLE_SEPARATOR: str = " · "
OSC_SET_WINDOW_AND_ICON_TITLE: str = "\x1b]0;"
BEL: str = "\x07"


def _build_session_title(agent_type: str, project_dir: Path) -> str:
    lead_name: str = agent_type.removeprefix(PLUGIN_AGENT_PREFIX)
    return f"codewright {lead_name}{TITLE_SEPARATOR}{project_dir.name}"


def _build_terminal_title_sequence(session_title: str) -> str:
    return f"{OSC_SET_WINDOW_AND_ICON_TITLE}{session_title}{BEL}"


def _build_hook_output(session_title: str) -> dict[str, Any]:
    return {
        "hookSpecificOutput": {"hookEventName": "SessionStart", "sessionTitle": session_title},
        "terminalSequence": _build_terminal_title_sequence(session_title),
    }


def main() -> int:
    hook_input: dict[str, Any] = json.load(sys.stdin)
    agent_type: str = hook_input.get("agent_type") or ""
    if not agent_type.startswith(PLUGIN_AGENT_PREFIX):
        return 0
    project_dir: Path = Path(os.environ.get("CLAUDE_PROJECT_DIR") or hook_input["cwd"])
    session_title: str = _build_session_title(agent_type, project_dir)
    hook_output: dict[str, Any] = _build_hook_output(session_title)
    print(json.dumps(hook_output))
    return 0


if __name__ == "__main__":
    sys.exit(main())
