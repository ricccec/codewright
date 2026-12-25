"""The open streams a hook has to know about, and which of them a role's report is about."""

import re
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from codewright_tools.streams.registry import Stream, list_open_streams  # noqa: E402
from codewright_tools.streams.report import format_outside_paths  # noqa: E402
from codewright_tools.streams.touched_paths import list_paths_outside_touches  # noqa: E402

__all__ = [
    "Stream",
    "find_open_streams",
    "format_outside_paths",
    "list_paths_outside_touches",
    "read_reported_milestones",
    "select_reported_streams",
]

MILESTONE_IN_REPORT_PATH: re.Pattern[str] = re.compile(r"\b(?:milestone|step)-(\d+)")


def find_open_streams(project_dir: Path) -> list[Stream]:
    try:
        return list_open_streams(project_dir)
    except (subprocess.CalledProcessError, OSError):
        return []


def read_reported_milestones(message: str) -> set[int]:
    return {int(number) for number in MILESTONE_IN_REPORT_PATH.findall(message)}


def select_reported_streams(streams: list[Stream], milestones: set[int]) -> list[Stream]:
    return [stream for stream in streams if stream.milestone in milestones]
