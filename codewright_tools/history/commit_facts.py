import re
import subprocess
from collections import Counter
from pathlib import Path, PurePosixPath
from typing import TypeAlias

from codewright_tools.history.errors import HistoryError
from codewright_tools.review.git_access import RANGE_SEPARATOR, list_commit_shas, run_git

TEST_FOLDERS = frozenset({"test", "tests", "spec", "specs", "__tests__", "testing"})
TEST_FILE: re.Pattern[str] = re.compile(r"^test_|[._-](?:test|tests|spec)\.|(?<=[a-z0-9])Tests?\.")
PROSE_SUFFIXES = frozenset({".md", ".rst", ".txt"})
RENAMED_PART: re.Pattern[str] = re.compile(r"\{[^{}]* => ([^{}]*)\}")
WHOLE_RENAME = " => "
BINARY_COUNT = "-"

CommitsByRepository: TypeAlias = dict[str, list[str]]
LineCounts: TypeAlias = dict[str, Counter[str]]


def resolve_commit(revision: str, repo: Path) -> str:
    return run_git(["rev-parse", "--verify", f"{revision}^{{commit}}"], repo).strip()


def resolve_commits(revisions: list[str], repo: Path) -> list[str]:
    shas: list[str] = []
    for revision in revisions:
        if revision.startswith("-"):
            raise HistoryError(f"commits: {revision!r} is not a commit")
        try:
            shas += list_commit_shas(revision, repo) if RANGE_SEPARATOR in revision else [resolve_commit(revision, repo)]
        except (subprocess.CalledProcessError, OSError) as error:
            raise HistoryError(f"commits: {revision!r} is not in {repo}") from error
    return list(dict.fromkeys(shas))


def read_new_path(path: str) -> str:
    renamed: str = RENAMED_PART.sub(r"\1", path).replace("//", "/")
    return renamed.rpartition(WHOLE_RENAME)[2]


def classify_path(path: PurePosixPath) -> str:
    return "tests" if TEST_FOLDERS.intersection(path.parts[:-1]) or TEST_FILE.search(path.name) else "code"


def is_left_out(path: PurePosixPath, artifacts: frozenset[PurePosixPath]) -> bool:
    return path.suffix in PROSE_SUFFIXES or any(path == artifact or artifact in path.parents for artifact in artifacts)


def count_lines(sha: str, repo: Path, artifacts: frozenset[PurePosixPath]) -> LineCounts:
    counts: LineCounts = {"code": Counter(), "tests": Counter()}
    for line in run_git(["show", "--numstat", "--format=", "-M", sha], repo).splitlines():
        added, removed, shown_path = line.split("\t", 2)
        path: PurePosixPath = PurePosixPath(read_new_path(shown_path))
        if added == BINARY_COUNT or is_left_out(path, artifacts):
            continue
        counts[classify_path(path)].update(added=int(added), removed=int(removed))
    return counts


def describe_commits(commits: CommitsByRepository, checkout: Path, artifacts: frozenset[PurePosixPath]) -> dict[str, object]:
    """How many there are, and the lines they changed outside prose and codewright's own artifacts."""
    total: LineCounts = {"code": Counter(added=0, removed=0), "tests": Counter(added=0, removed=0)}
    count: int = 0
    for repository, revisions in commits.items():
        repo: Path = checkout / repository
        for sha in resolve_commits(revisions, repo):
            count += 1
            for kind, lines in count_lines(sha, repo, artifacts).items():
                total[kind].update(lines)
    return {"commits": count, "lines": {kind: dict(lines) for kind, lines in total.items()}}
