import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path

BYTECODE_SUFFIX = ".pyc"
LISTING_SEPARATOR = "\0"
SOURCES_FOLDER = "tree"
TEMPORARY_FOLDER = "tmp"


@dataclass(frozen=True)
class ScratchTree:
    root: Path
    temporary: Path


def list_working_tree_paths(repo: Path) -> list[str]:
    listing: str = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        cwd=repo,
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return [path for path in listing.split(LISTING_SEPARATOR) if path and not path.endswith(BYTECODE_SUFFIX)]


def copy_working_tree(repo: Path, destination: Path) -> None:
    for relative in list_working_tree_paths(repo):
        source: Path = repo / relative
        if not source.is_file():
            continue
        target: Path = destination / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)


def create_scratch_trees(repo: Path, folder: Path, count: int) -> list[ScratchTree]:
    trees: list[ScratchTree] = [
        ScratchTree(folder / str(number) / SOURCES_FOLDER, folder / str(number) / TEMPORARY_FOLDER)
        for number in range(1, count + 1)
    ]
    for tree in trees:
        tree.temporary.mkdir(parents=True)
    first, *others = trees
    copy_working_tree(repo, first.root)
    for tree in others:
        shutil.copytree(first.root, tree.root, symlinks=True)
    return trees
