import json
from dataclasses import dataclass
from pathlib import Path

DEFAULT_TIMEOUT_SECONDS = 300
UTF8 = "utf-8"


class SpecError(ValueError):
    pass


@dataclass(frozen=True)
class Mutant:
    name: str
    file: str
    old: str
    new: str


@dataclass(frozen=True)
class MutationSpec:
    workdir: str
    command: tuple[str, ...]
    timeout_seconds: int
    mutants: tuple[Mutant, ...]


def parse_mutant(raw: dict[str, str]) -> Mutant:
    try:
        return Mutant(raw["name"], raw["file"], raw["old"], raw["new"])
    except KeyError as missing:
        raise SpecError(f"mutant {raw!r} lacks the key {missing}") from missing


def check_workdir_is_relative(workdir: str) -> None:
    if Path(workdir).is_absolute():
        raise SpecError(f"workdir {workdir!r} must be relative to the repository root, such as '.'")


def parse_spec(raw: dict) -> MutationSpec:
    try:
        check_workdir_is_relative(raw["workdir"])
        mutants: tuple[Mutant, ...] = tuple(parse_mutant(item) for item in raw["mutants"])
        return MutationSpec(
            raw["workdir"], tuple(raw["command"]), raw.get("timeout_seconds", DEFAULT_TIMEOUT_SECONDS), mutants
        )
    except KeyError as missing:
        raise SpecError(f"the spec lacks the key {missing}") from missing


def load_spec(path: Path) -> MutationSpec:
    try:
        raw: dict = json.loads(path.read_text(encoding=UTF8))
    except json.JSONDecodeError as error:
        raise SpecError(f"{path} is not valid JSON: {error}") from error
    return parse_spec(raw)
