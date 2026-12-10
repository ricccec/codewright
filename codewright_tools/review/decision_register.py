import re
from pathlib import Path, PurePosixPath

from codewright_tools.review.git_access import UTF8
from codewright_tools.review.project_config import PATHS_KEY, find_config_path, read_artifact_path

DECISIONS_KEY = "decisions"
DECISION_ID = r"[A-Z]{1,3}\d+"
DECISION_ID_WORD: re.Pattern[str] = re.compile(rf"\b{DECISION_ID}\b")
DECISION_HEADING: re.Pattern[str] = re.compile(rf"^#{{1,6}}\s+\**(?P<id>{DECISION_ID})\b", re.MULTILINE)


def find_project_root(directory: Path) -> Path:
    return find_config_path(directory).parent.parent


def read_decision_ids(directory: Path, config: dict[str, object]) -> frozenset[str]:
    paths: object = config.get(PATHS_KEY, {})
    if not isinstance(paths, dict):
        return frozenset()
    register_path: PurePosixPath | None = read_artifact_path(paths, DECISIONS_KEY)
    if register_path is None:
        return frozenset()
    register_file: Path = find_project_root(directory) / register_path
    if not register_file.is_file():
        return frozenset()
    register_text: str = register_file.read_text(encoding=UTF8)
    return frozenset(heading.group("id") for heading in DECISION_HEADING.finditer(register_text))
