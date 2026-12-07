import os
import subprocess
from dataclasses import dataclass
from pathlib import Path

import pytest

from codewright_tools.review.catalog import run_review
from codewright_tools.review.findings import RuleResult, Verdict

CLEAN_MESSAGE = "feat(service): add the clean module\n\nThe service had no module for this, so callers duplicated it."
GOOD_BODY = "\n\nThe old behaviour lost data, so callers retried."
CLEAN_SOURCE = "def build_greeting(name: str) -> str:\n    return f'hello {name}'\n"
CLEAN_TEST = "from service.src.clean import build_greeting\n\n\ndef test_greeting():\n    assert build_greeting('x') == 'hello x'\n"
UNUSED_IMPORT_SOURCE = "import sys\n\n\ndef build_greeting(name: str) -> str:\n    return f'hello {name}'\n"


@dataclass
class GitRepo:
    path: Path

    def run_git(self, *arguments: str) -> str:
        completed: subprocess.CompletedProcess[str] = subprocess.run(["git", *arguments], cwd=self.path, capture_output=True, text=True, check=True)
        return completed.stdout.strip()

    def write(self, relative_path: str, content: str) -> None:
        target: Path = self.path / relative_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")

    def commit(self, message: str) -> str:
        self.run_git("add", "-A")
        self.run_git("commit", "-q", "--allow-empty", "-m", message)
        return self.run_git("rev-parse", "HEAD")

    def review_since(self, base: str, include_working_tree: bool = False) -> dict[str, RuleResult]:
        results: list[RuleResult] = run_review(f"{base}..HEAD", include_working_tree, self.path)
        return {result.rule_id: result for result in results}


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> GitRepo:
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    for role in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{role}_NAME", "Reviewer")
        monkeypatch.setenv(f"GIT_{role}_EMAIL", "reviewer@example.invalid")
    created: GitRepo = GitRepo(tmp_path)
    created.run_git("init", "-q", "-b", "main")
    created.write("service/src/clean.py", CLEAN_SOURCE)
    created.write("service/tests/test_clean.py", CLEAN_TEST)
    created.commit(CLEAN_MESSAGE)
    return created


@pytest.fixture
def base_sha(repo: GitRepo) -> str:
    return repo.run_git("rev-parse", "HEAD")


def verdict_of(results: dict[str, RuleResult], rule_id: str) -> Verdict:
    return results[rule_id].verdict
