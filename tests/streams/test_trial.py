from pathlib import Path

import pytest

from codewright_tools.streams.__main__ import main
from tests.streams.conftest import run_git, write_config, write_file

FAILED = 1
REFUSED = 2
READ_OWN_SOURCE = "grep -q api backend/api.txt"
TRY = ["trial", "--break", "backend/api.txt"]


def assert_no_worktree_is_left(repo: Path) -> None:
    assert run_git(repo, "worktree", "list", "--porcelain").count("worktree ") == 1


def test_a_trial_passes_and_leaves_nothing_behind(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    write_config(repo, suites=READ_OWN_SOURCE)
    assert main(TRY) == 0
    output: str = capsys.readouterr().out
    assert "times as long" in output
    assert "\nisolated" in output
    assert_no_worktree_is_left(repo)
    assert run_git(repo, "status", "--porcelain") == ""


def test_a_suite_that_tests_the_main_checkout_is_reported_as_not_isolated(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write_config(repo, suites=f"cd {repo} && {READ_OWN_SOURCE}")
    assert main(TRY) == FAILED
    assert "NOT ISOLATED" in capsys.readouterr().out


def test_suites_that_share_a_resource_fail_the_trial(repo: Path, tmp_path: Path) -> None:
    lock: Path = tmp_path / "port"
    write_config(repo, suites=f"{READ_OWN_SOURCE} && mkdir {lock} && sleep 1 && rmdir {lock}")
    assert main(TRY) == FAILED
    assert_no_worktree_is_left(repo)


def test_each_trial_worktree_is_set_up_like_a_stream(repo: Path) -> None:
    write_file(repo, ".env", "KEY=1\n")
    write_config(repo, suites=f"test -f .env && {READ_OWN_SOURCE}", stream_setup='cp "$CODEWRIGHT_MAIN_CHECKOUT/.env" .env')
    assert main(TRY) == 0


def test_a_trial_is_refused_for_a_missing_file_or_beside_an_open_stream(repo: Path) -> None:
    assert main(["trial", "--break", "backend/none.txt"]) == REFUSED
    assert_no_worktree_is_left(repo)
    assert main(["open", "4", "--touches", "backend"]) == 0
    assert main(TRY) == REFUSED
