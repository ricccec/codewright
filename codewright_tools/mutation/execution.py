import os
import time
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from codewright_tools.mutation.scratch_tree import ScratchTree
from codewright_tools.mutation.spec import UTF8, Edit, Mutant, MutationSpec
from codewright_tools.mutation.test_run import TestRun, TestRunResult, run_test_command

COARSEST_BUILD_TIMESTAMP_SECONDS = 1


class Outcome(Enum):
    KILLED = "killed"
    SURVIVED = "survived"
    TIMED_OUT = "timed out"
    INVALID = "invalid"


OUTCOME_OF_RUN: dict[TestRun, Outcome] = {
    TestRun.PASSED: Outcome.SURVIVED,
    TestRun.FAILED: Outcome.KILLED,
    TestRun.TIMED_OUT: Outcome.TIMED_OUT,
}


class InvalidEditError(ValueError):
    pass


@dataclass(frozen=True)
class MutantResult:
    mutant: Mutant
    outcome: Outcome
    detail: str


def apply_edit(source: str, edit: Edit) -> str:
    occurrences: int = source.count(edit.old)
    if occurrences != 1:
        raise InvalidEditError(f"'old' occurs {occurrences} times in {edit.file}, expected exactly 1")
    if edit.old == edit.new:
        raise InvalidEditError("'old' and 'new' are the same, the mutant changes nothing")
    return source.replace(edit.old, edit.new)


def mutate_sources(root: Path, edits: tuple[Edit, ...]) -> dict[Path, bytes]:
    sources: dict[Path, str] = {}
    for edit in edits:
        target: Path = root / edit.file
        if not target.is_file():
            raise InvalidEditError(f"{edit.file} does not exist")
        source: str = sources[target] if target in sources else target.read_bytes().decode(UTF8)
        sources[target] = apply_edit(source, edit)
    return {target: source.encode(UTF8) for target, source in sources.items()}


def write_newer_than_any_build(target: Path, content: bytes) -> None:
    """`make` may compare whole seconds: a source written in the second its object was built looks unchanged."""
    target.write_bytes(content)
    timestamp: float = time.time() + COARSEST_BUILD_TIMESTAMP_SECONDS
    os.utime(target, (timestamp, timestamp))


def run_mutant(tree: ScratchTree, spec: MutationSpec, mutant: Mutant, log: Path) -> MutantResult:
    try:
        mutated: dict[Path, bytes] = mutate_sources(tree.root, mutant.edits)
    except InvalidEditError as problem:
        return MutantResult(mutant, Outcome.INVALID, str(problem))
    originals: dict[Path, bytes] = {target: target.read_bytes() for target in mutated}
    try:
        for target, content in mutated.items():
            write_newer_than_any_build(target, content)
        result: TestRunResult = run_test_command(tree, spec.workdir, mutant.command, spec.timeout_seconds, log)
    finally:
        for target, content in originals.items():
            write_newer_than_any_build(target, content)
    detail: str = result.output_tail if result.run is TestRun.FAILED else ""
    return MutantResult(mutant, OUTCOME_OF_RUN[result.run], detail)
