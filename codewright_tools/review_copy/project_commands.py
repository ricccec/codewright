from dataclasses import dataclass
from pathlib import Path

from codewright_tools.review.project_config import CONFIG_RELATIVE_PATH, read_project_config
from codewright_tools.review_copy.request import RequestError

SUITES_KEY = "suites"
CHECKER_KEY = "checker"
REPOSITORIES_KEY = "repositories"


@dataclass(frozen=True)
class ProjectCommands:
    suites: tuple[str, ...]
    checker: str


def is_command(value: object) -> bool:
    return isinstance(value, str) and value.strip() != ""


def read_suites(config: dict[str, object]) -> tuple[str, ...]:
    value: object = config.get(SUITES_KEY)
    commands: list[object] = value if isinstance(value, list) else [value]
    if not commands or not all(is_command(command) for command in commands):
        raise RequestError(f"{CONFIG_RELATIVE_PATH}: {SUITES_KEY} must be a command or a list of commands")
    return tuple(str(command) for command in commands)


def read_project_commands(repo: Path) -> ProjectCommands:
    config: dict[str, object] = read_project_config(repo)
    if config.get(REPOSITORIES_KEY):
        raise RequestError(
            f"{CONFIG_RELATIVE_PATH} lists {REPOSITORIES_KEY}: a copy of one would still run against the others' working trees"
        )
    checker: object = config.get(CHECKER_KEY)
    if not is_command(checker):
        raise RequestError(f"{CONFIG_RELATIVE_PATH}: {CHECKER_KEY} must be a command")
    return ProjectCommands(read_suites(config), str(checker))
