import json
import subprocess
from pathlib import Path

import pytest

PASSING_COMMAND = "true"


def run_git(checkout: Path, *arguments: str) -> str:
    return subprocess.run(["git", *arguments], cwd=checkout, capture_output=True, text=True, check=True).stdout


def write_file(checkout: Path, relative: str, text: str) -> None:
    (checkout / relative).parent.mkdir(parents=True, exist_ok=True)
    (checkout / relative).write_text(text, encoding="utf-8")


def commit_file(checkout: Path, relative: str, text: str) -> str:
    write_file(checkout, relative, text)
    run_git(checkout, "add", "--", relative)
    run_git(checkout, "commit", "-qm", f"feat(x): write {relative}")
    return run_git(checkout, "rev-parse", "HEAD").strip()


def write_config(checkout: Path, **settings: object) -> None:
    config: dict[str, object] = {"suites": PASSING_COMMAND, "checker": PASSING_COMMAND, "max_streams": 2, **settings}
    config_text: str = json.dumps(config)
    write_file(checkout, ".claude/codewright.json", config_text)


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    root: Path = (tmp_path / "repo").resolve()
    root.mkdir()
    run_git(root, "init", "-q", "-b", "main")
    run_git(root, "config", "user.name", "t")
    run_git(root, "config", "user.email", "t@example.com")
    write_file(root, "backend/api.txt", "api\n")
    write_file(root, "frontend/page.txt", "page\n")
    write_file(root, ".gitignore", ".claude/codewright.json\n.env\n")
    run_git(root, "add", "-A")
    run_git(root, "commit", "-qm", "chore: start")
    write_config(root)
    monkeypatch.chdir(root)
    monkeypatch.delenv("CODEWRIGHT_CONFIG", raising=False)
    return root
