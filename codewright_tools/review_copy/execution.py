import os
import subprocess
from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

from codewright_tools.review_copy.project_commands import ProjectCommands

PLUGIN_BIN: Path = Path(__file__).resolve().parents[2] / "bin"


@dataclass(frozen=True)
class CommandRun:
    command: str
    exit_code: int
    log: Path


@dataclass(frozen=True)
class ReviewRuns:
    suites: tuple[CommandRun, ...]
    checker: CommandRun


def build_environment() -> dict[str, str]:
    search_path: str = os.pathsep.join([str(PLUGIN_BIN), os.environ.get("PATH", "")])
    return {**os.environ, "PATH": search_path, "PYTHONDONTWRITEBYTECODE": "1"}


def run_command(command: str, folder: Path, log: Path) -> CommandRun:
    with log.open("wb") as output:
        completed: subprocess.CompletedProcess[bytes] = subprocess.run(
            command,
            shell=True,
            cwd=folder,
            env=build_environment(),
            stdin=subprocess.DEVNULL,
            stdout=output,
            stderr=subprocess.STDOUT,
        )
    return CommandRun(command, completed.returncode, log)


def run_review_commands(commands: ProjectCommands, repo: Path, scratch: Path, log_folder: Path) -> ReviewRuns:
    with ThreadPoolExecutor(max_workers=len(commands.suites) + 1) as pool:
        checker: Future[CommandRun] = pool.submit(run_command, commands.checker, repo, log_folder / "checker.log")
        suites: list[Future[CommandRun]] = [
            pool.submit(run_command, command, scratch, log_folder / f"suite-{number}.log")
            for number, command in enumerate(commands.suites, start=1)
        ]
        return ReviewRuns(tuple(suite.result() for suite in suites), checker.result())
