import json
import os
from dataclasses import dataclass
from pathlib import Path

DEFAULT_TIMEOUT_SECONDS = 300
DEFAULT_CORES_PER_JOB = 2
UTF8 = "utf-8"


class SpecError(ValueError):
    pass


@dataclass(frozen=True)
class Edit:
    file: str
    old: str
    new: str


@dataclass(frozen=True)
class Mutant:
    name: str
    edits: tuple[Edit, ...]
    command: tuple[str, ...]


@dataclass(frozen=True)
class MutationSpec:
    workdir: str
    timeout_seconds: int
    jobs: int
    mutants: tuple[Mutant, ...]


def parse_edit(raw: dict[str, str]) -> Edit:
    return Edit(raw["file"], raw["old"], raw["new"])


def parse_command(raw: object) -> tuple[str, ...]:
    if not isinstance(raw, list) or not raw or not all(isinstance(word, str) for word in raw):
        raise SpecError(f"command {raw!r} must be a non-empty list of words")
    return tuple(raw)


def parse_mutant(raw: dict, shared_command: object) -> Mutant:
    try:
        raw_edits: list[dict[str, str]] = raw["edits"] if "edits" in raw else [raw]
        edits: tuple[Edit, ...] = tuple(parse_edit(item) for item in raw_edits)
        name: str = raw["name"]
    except KeyError as missing:
        raise SpecError(f"mutant {raw!r} lacks the key {missing}") from missing
    if not edits:
        raise SpecError(f"mutant {name!r} has no edits")
    own_command: object = raw.get("command", shared_command)
    if own_command is None:
        raise SpecError(f"mutant {name!r} has no command, and the spec gives none for all mutants")
    command: tuple[str, ...] = parse_command(own_command)
    return Mutant(name, edits, command)


def check_workdir_is_relative(workdir: str) -> None:
    if Path(workdir).is_absolute():
        raise SpecError(f"workdir {workdir!r} must be relative to the repository root, such as '.'")


def compute_default_jobs() -> int:
    return max(1, (os.cpu_count() or 1) // DEFAULT_CORES_PER_JOB)


def parse_jobs(raw: object) -> int:
    if not isinstance(raw, int) or isinstance(raw, bool) or raw < 1:
        raise SpecError(f"jobs {raw!r} must be a whole number of at least 1")
    return raw


def parse_spec(raw: dict) -> MutationSpec:
    try:
        workdir: str = raw["workdir"]
        raw_mutants: list[dict] = raw["mutants"]
    except KeyError as missing:
        raise SpecError(f"the spec lacks the key {missing}") from missing
    check_workdir_is_relative(workdir)
    mutants: tuple[Mutant, ...] = tuple(parse_mutant(item, raw.get("command")) for item in raw_mutants)
    jobs: int = parse_jobs(raw["jobs"]) if "jobs" in raw else compute_default_jobs()
    return MutationSpec(workdir, raw.get("timeout_seconds", DEFAULT_TIMEOUT_SECONDS), jobs, mutants)


def load_spec(path: Path) -> MutationSpec:
    try:
        raw: dict = json.loads(path.read_text(encoding=UTF8))
    except json.JSONDecodeError as error:
        raise SpecError(f"{path} is not valid JSON: {error}") from error
    return parse_spec(raw)
