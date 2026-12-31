"""The history file: one JSON line per finished milestone."""

import json
from pathlib import Path, PurePosixPath
from typing import TypeAlias

from codewright_tools.history.errors import HistoryError
from codewright_tools.history.milestone_names import MilestoneName
from codewright_tools.review.project_config import CONFIG_RELATIVE_PATH, PATHS_KEY, read_artifact_path, read_project_config

HISTORY_KEY = "history"
STATUS_KEY = "status"
DEFAULT_HISTORY_NAME = "history.jsonl"
UTF8 = "utf-8"

MilestoneRecord: TypeAlias = dict[str, object]


def find_history_path(checkout: Path) -> Path:
    """The config's `paths.history`, or a file beside the status page for a project set up without one."""
    config: dict[str, object] = read_project_config(checkout)
    paths: object = config.get(PATHS_KEY)
    if not isinstance(paths, dict):
        raise HistoryError(f"{CONFIG_RELATIVE_PATH} has no {PATHS_KEY}: set codewright up first")
    if configured := read_artifact_path(paths, HISTORY_KEY):
        return checkout / configured
    status_page: PurePosixPath | None = read_artifact_path(paths, STATUS_KEY)
    if status_page is None:
        raise HistoryError(f"{CONFIG_RELATIVE_PATH} names neither {PATHS_KEY}.{HISTORY_KEY} nor {PATHS_KEY}.{STATUS_KEY}")
    return checkout / status_page.with_name(DEFAULT_HISTORY_NAME)


def read_history(path: Path) -> list[MilestoneRecord]:
    if not path.is_file():
        return []
    return [json.loads(line) for line in path.read_text(encoding=UTF8).splitlines() if line.strip()]


def read_name(record: MilestoneRecord) -> MilestoneName:
    plan_stage: object = record.get("plan_stage")
    return MilestoneName(str(record["milestone"]), plan_stage if isinstance(plan_stage, int) else None)


def write_history(path: Path, records: list[MilestoneRecord]) -> None:
    lines: list[str] = [json.dumps(record, ensure_ascii=False) + "\n" for record in records]
    path.parent.mkdir(parents=True, exist_ok=True)
    unfinished: Path = path.with_name(f"{path.name}.tmp")
    unfinished.write_text("".join(lines), encoding=UTF8)
    unfinished.replace(path)
