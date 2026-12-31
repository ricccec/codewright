import json
import os
import subprocess
from pathlib import Path, PurePosixPath

from codewright_tools.review.git_access import UTF8, run_git
from codewright_tools.streams.registry import Stream, find_stream_of_checkout

CONFIG_RELATIVE_PATH: Path = Path(".claude/codewright.json")
PROJECT_CONFIG_VARIABLE = "CODEWRIGHT_CONFIG"
PATHS_KEY = "paths"
ARTIFACT_PATH_KEYS: tuple[str, ...] = ("master_plan", "refactor_plan", "decisions", "status", "history", "backlog", "design", "plans", "reviews")


def find_repository_root(directory: Path) -> Path:
    try:
        root_listing: str = run_git(["rev-parse", "--show-toplevel"], directory)
    except subprocess.CalledProcessError:
        return directory
    return Path(root_listing.strip())


def find_main_checkout(directory: Path) -> Path:
    try:
        stream: Stream | None = find_stream_of_checkout(directory)
    except subprocess.CalledProcessError:
        return directory
    return stream.main_checkout if stream else find_repository_root(directory)


def find_config_path(directory: Path) -> Path:
    from_environment: str | None = os.environ.get(PROJECT_CONFIG_VARIABLE)
    if from_environment:
        return Path(from_environment)
    return find_main_checkout(directory) / CONFIG_RELATIVE_PATH


def read_project_config(directory: Path) -> dict[str, object]:
    config_path: Path = find_config_path(directory)
    if not config_path.is_file():
        return {}
    config: object = json.loads(config_path.read_text(encoding=UTF8))
    if not isinstance(config, dict):
        raise ValueError(f"{CONFIG_RELATIVE_PATH}: the config must be a JSON object")
    return config


def read_artifact_path(paths: dict[str, object], key: str) -> PurePosixPath | None:
    value: object = paths.get(key)
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError(f"{CONFIG_RELATIVE_PATH}: {PATHS_KEY}.{key} must be a path")
    return PurePosixPath(value)


def list_artifact_paths(config: dict[str, object]) -> frozenset[PurePosixPath]:
    paths: object = config.get(PATHS_KEY, {})
    if not isinstance(paths, dict):
        raise ValueError(f"{CONFIG_RELATIVE_PATH}: {PATHS_KEY} must be an object")
    artifact_paths: list[PurePosixPath | None] = [read_artifact_path(paths, key) for key in ARTIFACT_PATH_KEYS]
    return frozenset(path for path in artifact_paths if path is not None)
