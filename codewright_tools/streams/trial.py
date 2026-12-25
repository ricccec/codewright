"""Runs the suites in one worktree alone, then in two at once, to show whether two streams can work side by side."""

import tempfile
import time
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import dataclass
from pathlib import Path

from codewright_tools.review.git_access import UTF8, run_git
from codewright_tools.review.project_config import read_project_config
from codewright_tools.review_copy.execution import CommandRun, run_command
from codewright_tools.review_copy.project_commands import read_project_commands
from codewright_tools.streams.opening import WORKTREES_FOLDER, ignore_worktrees_folder, set_up_worktree
from codewright_tools.streams.registry import StreamError, list_open_streams
from codewright_tools.streams.touched_paths import normalize_touched_path

TRIAL_NAMES = ("trial-1", "trial-2")
BROKEN_CONTENT = "<<< broken on purpose by codewright-stream trial >>>\n"


@dataclass(frozen=True)
class SuitesRun:
    label: str
    seconds: float
    suites: tuple[CommandRun, ...]

    @property
    def passed(self) -> bool:
        return all(run.exit_code == 0 for run in self.suites)


@dataclass(frozen=True)
class Trial:
    alone: SuitesRun
    together: tuple[SuitesRun, ...]
    broken: SuitesRun

    @property
    def slowdown(self) -> float:
        return max(run.seconds for run in self.together) / self.alone.seconds

    @property
    def succeeded(self) -> bool:
        return self.alone.passed and all(run.passed for run in self.together) and not self.broken.passed


def run_suites(label: str, commands: tuple[str, ...], folder: Path, log_folder: Path) -> SuitesRun:
    run_logs: Path = log_folder / label.replace(" ", "-")
    run_logs.mkdir()
    started: float = time.monotonic()
    with ThreadPoolExecutor(max_workers=len(commands)) as pool:
        logs: list[Path] = [run_logs / f"suite-{number}.log" for number in range(1, len(commands) + 1)]
        suites: tuple[CommandRun, ...] = tuple(pool.map(run_command, commands, [folder] * len(commands), logs))
    return SuitesRun(label, time.monotonic() - started, suites)


@contextmanager
def create_trial_worktree(name: str, main_checkout: Path, config: dict[str, object]) -> Iterator[Path]:
    worktree: Path = main_checkout / WORKTREES_FOLDER / name
    ignore_worktrees_folder(worktree, main_checkout)
    run_git(["worktree", "add", "--detach", str(worktree), "HEAD"], main_checkout)
    try:
        set_up_worktree(worktree, main_checkout, config)
        yield worktree
    finally:
        run_git(["worktree", "remove", "--force", str(worktree)], main_checkout)


def run_trial(broken_path: str, main_checkout: Path) -> Trial:
    if list_open_streams(main_checkout):
        raise StreamError("a stream is open: its work would change the times, so try once it is closed")
    commands: tuple[str, ...] = read_project_commands(main_checkout).suites
    config: dict[str, object] = read_project_config(main_checkout)
    log_folder: Path = Path(tempfile.mkdtemp(prefix="codewright-trial-"))
    first_name, second_name = TRIAL_NAMES
    with (
        create_trial_worktree(first_name, main_checkout, config) as first,
        create_trial_worktree(second_name, main_checkout, config) as second,
        ThreadPoolExecutor(max_workers=len(TRIAL_NAMES)) as pool,
    ):
        broken_file: Path = first / normalize_touched_path(broken_path)
        if not broken_file.is_file():
            raise StreamError(f"{broken_path}: not a file of the last commit")
        alone: SuitesRun = run_suites("alone", commands, first, log_folder)
        beside: list[SuitesRun] = list(
            pool.map(lambda label, folder: run_suites(label, commands, folder, log_folder), ("together 1", "together 2"), (first, second))
        )
        broken_file.write_text(BROKEN_CONTENT, encoding=UTF8)
        broken: SuitesRun = run_suites("broken", commands, first, log_folder)
    return Trial(alone, tuple(beside), broken)
