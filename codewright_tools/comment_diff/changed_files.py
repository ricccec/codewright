"""
The files a change touches, read from git: the paths that differ from a revision, with their status, and the bytes of a file at the revision and in the working tree.
"""
import subprocess
from dataclasses import dataclass
from pathlib import Path

MODIFIED_STATUS = "M"


@dataclass(frozen=True)
class ChangedFile:
    status: str
    path: str


def run_git_for_bytes(arguments: list[str], repo: Path) -> bytes:
    command: list[str] = ["git", "-c", "core.quotepath=false", *arguments]
    completed: subprocess.CompletedProcess[bytes] = subprocess.run(command, cwd=repo, capture_output=True, check=True)
    return completed.stdout


def list_changed_files(base: str, repo: Path) -> list[ChangedFile]:
    listing: bytes = run_git_for_bytes(["diff", "--name-status", "--no-renames", base], repo)
    changed: list[ChangedFile] = []
    for line in listing.decode("utf-8").splitlines():
        status, _, path = line.partition("\t")
        changed.append(ChangedFile(status=status, path=path))
    return changed


def read_file_at_revision(base: str, path: str, repo: Path) -> bytes:
    return run_git_for_bytes(["show", f"{base}:{path}"], repo)


def read_file_in_working_tree(path: str, repo: Path) -> bytes:
    return (repo / path).read_bytes()
