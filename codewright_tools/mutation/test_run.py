import os
import subprocess
from dataclasses import dataclass
from enum import Enum
from pathlib import Path

from codewright_tools.mutation.process_tree import kill_process_tree
from codewright_tools.mutation.scratch_tree import ScratchTree
from codewright_tools.mutation.spec import UTF8

FAILURE_TAIL_LINES = 3
TAIL_SEPARATOR = " / "
TABLE_CELL_SEPARATOR = "|"
ESCAPED_CELL_SEPARATOR = "\\|"


class TestRun(Enum):
    __test__ = False
    PASSED = "passed"
    FAILED = "failed"
    TIMED_OUT = "timed out"


@dataclass(frozen=True)
class TestRunResult:
    __test__ = False
    run: TestRun
    output_tail: str


def summarize_output_tail(log: Path) -> str:
    output: str = log.read_text(encoding=UTF8, errors="replace")
    lines: list[str] = [line.strip() for line in output.splitlines() if line.strip()]
    tail: str = TAIL_SEPARATOR.join(lines[-FAILURE_TAIL_LINES:])
    return tail.replace(TABLE_CELL_SEPARATOR, ESCAPED_CELL_SEPARATOR)


def build_environment(tree: ScratchTree) -> dict[str, str]:
    return {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "TMPDIR": str(tree.temporary)}


def run_test_command(
    tree: ScratchTree, workdir: str, command: tuple[str, ...], timeout_seconds: int, log: Path
) -> TestRunResult:
    environment: dict[str, str] = build_environment(tree)
    with log.open("wb") as output:
        process: subprocess.Popen[bytes] = subprocess.Popen(
            command,
            cwd=tree.root / workdir,
            env=environment,
            stdin=subprocess.DEVNULL,
            stdout=output,
            stderr=subprocess.STDOUT,
        )
        try:
            exit_code: int = process.wait(timeout=timeout_seconds)
        except subprocess.TimeoutExpired:
            kill_process_tree(process.pid)
            process.wait()
            return TestRunResult(TestRun.TIMED_OUT, "")
    run: TestRun = TestRun.PASSED if exit_code == 0 else TestRun.FAILED
    output_tail: str = summarize_output_tail(log)
    return TestRunResult(run, output_tail)
