import os
import shutil
import subprocess
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

UTF8 = "utf-8"
RANGE_SEPARATOR = ".."
WORKING_TREE_BASE = "HEAD"
INDEX_FILE_VARIABLE = "GIT_INDEX_FILE"
SCRATCH_INDEX_NAME = "index"


def run_git(arguments: list[str], repo: Path) -> str:
    command: list[str] = ["git", "-c", "core.quotepath=false", *arguments]
    completed: subprocess.CompletedProcess[str] = subprocess.run(
        command, cwd=repo, capture_output=True, text=True, encoding=UTF8, errors="replace", check=True
    )
    return completed.stdout


def split_range(range_spec: str) -> tuple[str, str]:
    base, separator, target = range_spec.partition(RANGE_SEPARATOR)
    if not separator or not base or not target or target.startswith("."):
        raise ValueError(f"expected a range written A..B, got {range_spec!r}")
    return base, target


def list_commit_shas(range_spec: str, repo: Path) -> list[str]:
    listing: str = run_git(["rev-list", "--no-merges", "--reverse", range_spec], repo)
    return listing.split()


def read_commit_message(sha: str, repo: Path) -> str:
    return run_git(["log", "-1", "--format=%B", sha], repo)


def read_file_at_revision(revision: str, path: str, repo: Path) -> str:
    return run_git(["show", f"{revision}:{path}"], repo)


def read_diff(base: str, target: str | None, repo: Path) -> str:
    revisions: list[str] = [base] if target is None else [base, target]
    return run_git(["diff", "-U0", "--no-color", "-M", *revisions], repo)


def read_name_status(base: str, target: str | None, repo: Path) -> str:
    revisions: list[str] = [base] if target is None else [base, target]
    return run_git(["diff", "--name-status", "-M", *revisions], repo)


def list_untracked_paths(repo: Path) -> list[str]:
    listing: str = run_git(["ls-files", "--others", "--exclude-standard"], repo)
    return listing.splitlines()


@contextmanager
def use_scratch_index_with_intent_to_add(paths: list[str], repo: Path) -> Iterator[None]:
    real_index: Path = repo / run_git(["rev-parse", "--git-path", "index"], repo).strip()
    previous_index: str | None = os.environ.get(INDEX_FILE_VARIABLE)
    with tempfile.TemporaryDirectory() as scratch_folder:
        scratch_index: Path = Path(scratch_folder) / SCRATCH_INDEX_NAME
        if real_index.is_file():
            shutil.copyfile(real_index, scratch_index)
        os.environ[INDEX_FILE_VARIABLE] = str(scratch_index)
        try:
            run_git(["add", "--intent-to-add", "--", *paths], repo)
            yield
        finally:
            if previous_index is None:
                os.environ.pop(INDEX_FILE_VARIABLE, None)
            else:
                os.environ[INDEX_FILE_VARIABLE] = previous_index
