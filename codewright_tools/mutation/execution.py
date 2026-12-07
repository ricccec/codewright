import os
import subprocess
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from codewright_tools.mutation.spec import UTF8, Mutant, MutationSpec

NO_BYTECODE_ENV = {"PYTHONDONTWRITEBYTECODE": "1"}
FAILURE_TAIL_LINES = 3
TAIL_SEPARATOR = " / "
TABLE_CELL_SEPARATOR = "|"
ESCAPED_CELL_SEPARATOR = "\\|"


class TestRun(Enum):
    __test__ = False
    PASSED = "passed"
    FAILED = "failed"
    TIMED_OUT = "timed out"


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


@dataclass(frozen=True)
class TestRunResult:
    __test__ = False
    run: TestRun
    output_tail: str


@dataclass(frozen=True)
class MutantResult:
    mutant: Mutant
    outcome: Outcome
    detail: str


def summarize_output_tail(completed: subprocess.CompletedProcess[bytes]) -> str:
    output: str = (completed.stdout + completed.stderr).decode(UTF8, errors="replace")
    lines: list[str] = [line.strip() for line in output.splitlines() if line.strip()]
    tail: str = TAIL_SEPARATOR.join(lines[-FAILURE_TAIL_LINES:])
    return tail.replace(TABLE_CELL_SEPARATOR, ESCAPED_CELL_SEPARATOR)


def run_test_command(scratch: Path, spec: MutationSpec) -> TestRunResult:
    environment: dict[str, str] = {**os.environ, **NO_BYTECODE_ENV}
    try:
        completed: subprocess.CompletedProcess[bytes] = subprocess.run(
            spec.command,
            cwd=scratch / spec.workdir,
            env=environment,
            capture_output=True,
            timeout=spec.timeout_seconds,
        )
    except subprocess.TimeoutExpired:
        return TestRunResult(TestRun.TIMED_OUT, "")
    run: TestRun = TestRun.PASSED if completed.returncode == 0 else TestRun.FAILED
    return TestRunResult(run, summarize_output_tail(completed))


def describe_invalid_mutant(source: str, mutant: Mutant) -> str | None:
    occurrences: int = source.count(mutant.old)
    if occurrences != 1:
        return f"'old' occurs {occurrences} times in {mutant.file}, expected exactly 1"
    if mutant.old == mutant.new:
        return "'old' and 'new' are the same, the mutant changes nothing"
    return None


def run_mutant(scratch: Path, spec: MutationSpec, mutant: Mutant) -> MutantResult:
    target: Path = scratch / mutant.file
    if not target.is_file():
        return MutantResult(mutant, Outcome.INVALID, f"{mutant.file} does not exist")
    original: bytes = target.read_bytes()
    source: str = original.decode(UTF8)
    problem: str | None = describe_invalid_mutant(source, mutant)
    if problem is not None:
        return MutantResult(mutant, Outcome.INVALID, problem)
    target.write_bytes(source.replace(mutant.old, mutant.new).encode(UTF8))
    try:
        result: TestRunResult = run_test_command(scratch, spec)
    finally:
        target.write_bytes(original)
    detail: str = result.output_tail if result.run is TestRun.FAILED else ""
    return MutantResult(mutant, OUTCOME_OF_RUN[result.run], detail)
