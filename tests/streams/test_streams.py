from pathlib import Path

import pytest

from codewright_tools.review.project_config import find_config_path
from codewright_tools.streams.__main__ import main
from tests.streams.conftest import commit_file, run_git, write_config, write_file

LANDED = 0
FAILED = 1
REFUSED = 2


def stream_worktree(repo: Path, milestone: int) -> Path:
    return repo / ".claude" / "worktrees" / f"milestone-{milestone:02d}"


def open_backend_stream(repo: Path) -> Path:
    assert main(["open", "4", "--touches", "backend"]) == 0
    return stream_worktree(repo, 4)


def test_an_opened_stream_has_its_own_worktree_and_branch_and_leaves_the_main_checkout_clean(repo: Path) -> None:
    worktree: Path = open_backend_stream(repo)
    assert (worktree / "backend/api.txt").is_file()
    assert run_git(worktree, "branch", "--show-current").strip() == "codewright/milestone-04"
    assert run_git(repo, "status", "--porcelain") == ""


def test_streams_of_separate_subtrees_are_open_together(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    open_backend_stream(repo)
    assert main(["open", "5", "--touches", "frontend"]) == 0
    capsys.readouterr()
    assert main(["list"]) == 0
    output: str = capsys.readouterr().out
    assert "milestone 4:" in output
    assert "milestone 5:" in output


@pytest.mark.parametrize("touched", ["backend", "backend/models", "."])
def test_a_stream_overlapping_an_open_one_is_refused(repo: Path, touched: str, capsys: pytest.CaptureFixture[str]) -> None:
    open_backend_stream(repo)
    assert main(["open", "5", "--touches", touched]) == REFUSED
    assert "milestone 4 touches" in capsys.readouterr().err
    assert not stream_worktree(repo, 5).exists()


def test_a_folder_that_only_shares_a_name_prefix_does_not_overlap(repo: Path) -> None:
    open_backend_stream(repo)
    assert main(["open", "5", "--touches", "backend-tools"]) == 0


def test_a_milestone_with_a_letter_has_a_stream_of_its_own(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    write_config(repo, max_streams=3)
    assert main(["open", "10", "--touches", "docs"]) == 0
    assert main(["open", "4b", "--touches", "frontend"]) == 0
    open_backend_stream(repo)
    capsys.readouterr()
    assert main(["list"]) == 0
    listing: str = capsys.readouterr().out
    assert listing.index("milestone 4:") < listing.index("milestone 4b:") < listing.index("milestone 10:")
    assert main(["close", "04B"]) == 0
    assert not (repo / ".claude/worktrees/milestone-04b").exists()


@pytest.mark.parametrize("milestone", ["b", "4bc", "4-b", "../4"])
def test_a_milestone_that_is_no_number_is_refused(repo: Path, milestone: str) -> None:
    with pytest.raises(SystemExit) as refusal:
        main(["open", milestone, "--touches", "backend"])
    assert refusal.value.code == REFUSED


def test_a_second_stream_for_the_same_milestone_is_refused(repo: Path) -> None:
    open_backend_stream(repo)
    assert main(["open", "4", "--touches", "frontend"]) == REFUSED


@pytest.mark.parametrize("touched", ["/etc", "../sibling"])
def test_a_touched_path_outside_the_repository_is_refused(repo: Path, touched: str) -> None:
    assert main(["open", "4", "--touches", touched]) == REFUSED


def test_opening_is_refused_only_for_uncommitted_files_the_stream_touches(repo: Path) -> None:
    write_file(repo, "backend/api.txt", "changed\n")
    assert main(["open", "4", "--touches", "backend"]) == REFUSED
    assert main(["open", "5", "--touches", "frontend"]) == 0


def test_opening_from_a_stream_is_refused(repo: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    worktree: Path = open_backend_stream(repo)
    monkeypatch.chdir(worktree)
    assert main(["open", "5", "--touches", "frontend"]) == REFUSED


def test_a_project_of_several_repositories_is_refused(repo: Path) -> None:
    write_config(repo, repositories=[".", "../sibling"])
    assert main(["open", "4", "--touches", "backend"]) == REFUSED


def test_the_setup_command_prepares_the_worktree_from_the_main_checkout(repo: Path) -> None:
    write_file(repo, ".env", "KEY=1\n")
    write_config(repo, stream_setup='cp "$CODEWRIGHT_MAIN_CHECKOUT/.env" .env')
    worktree: Path = open_backend_stream(repo)
    assert (worktree / ".env").read_text() == "KEY=1\n"


@pytest.mark.parametrize("setup", ["echo no network; exit 3", "touch leftover.txt"])
def test_a_setup_that_fails_or_leaves_files_opens_no_stream(repo: Path, setup: str) -> None:
    write_config(repo, stream_setup=setup)
    assert main(["open", "4", "--touches", "backend"]) == REFUSED
    assert not stream_worktree(repo, 4).exists()
    assert run_git(repo, "branch", "--list", "codewright/*") == ""


def test_a_stream_reads_the_config_of_the_main_checkout(repo: Path) -> None:
    worktree: Path = open_backend_stream(repo)
    assert find_config_path(worktree) == repo / ".claude/codewright.json"


def test_check_names_committed_and_uncommitted_files_outside_the_touched_paths(
    repo: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    worktree: Path = open_backend_stream(repo)
    commit_file(worktree, "backend/new.txt", "new\n")
    assert main(["check", "4"]) == 0
    commit_file(worktree, "frontend/page.txt", "changed\n")
    write_file(worktree, "notes.txt", "note\n")
    capsys.readouterr()
    assert main(["check", "4"]) == FAILED
    output: str = capsys.readouterr().out
    assert "- frontend/page.txt" in output
    assert "- notes.txt" in output
    assert "backend/new.txt" not in output


def test_landing_on_an_unmoved_target_fast_forwards_without_running_the_suites(repo: Path) -> None:
    worktree: Path = open_backend_stream(repo)
    tip: str = commit_file(worktree, "backend/new.txt", "new\n")
    write_config(repo, suites="false")
    assert main(["land", "4"]) == LANDED
    assert run_git(repo, "rev-parse", "main").strip() == tip
    assert (repo / "backend/new.txt").is_file()


def test_landing_on_a_moved_target_runs_the_suites_on_the_combined_tree(repo: Path) -> None:
    worktree: Path = open_backend_stream(repo)
    commit_file(worktree, "backend/new.txt", "new\n")
    commit_file(repo, "frontend/new.txt", "new\n")
    write_config(repo, suites="test -f backend/new.txt && test -f frontend/new.txt")
    assert main(["land", "4"]) == LANDED
    assert run_git(repo, "rev-list", "--merges", "--count", "main").strip() == "0"
    assert (repo / "backend/new.txt").is_file()


@pytest.mark.parametrize("failing", ["suites", "checker"])
def test_nothing_lands_when_a_run_fails_on_the_combined_tree(repo: Path, failing: str) -> None:
    worktree: Path = open_backend_stream(repo)
    commit_file(worktree, "backend/new.txt", "new\n")
    target: str = commit_file(repo, "frontend/new.txt", "new\n")
    write_config(repo, **{failing: "echo broken; exit 1"})
    assert main(["land", "4"]) == FAILED
    assert run_git(repo, "rev-parse", "main").strip() == target
    write_config(repo)
    assert main(["land", "4"]) == LANDED


def test_a_failed_landing_is_not_landed_by_trying_again(repo: Path) -> None:
    worktree: Path = open_backend_stream(repo)
    commit_file(worktree, "backend/new.txt", "new\n")
    commit_file(repo, "frontend/new.txt", "new\n")
    write_config(repo, suites="false")
    assert main(["land", "4"]) == FAILED
    assert main(["land", "4"]) == FAILED


def test_a_rebase_conflict_is_undone_and_names_the_file(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    worktree: Path = open_backend_stream(repo)
    tip: str = commit_file(worktree, "backend/api.txt", "stream\n")
    commit_file(repo, "backend/api.txt", "main\n")
    assert main(["land", "4"]) == REFUSED
    assert "backend/api.txt" in capsys.readouterr().err
    assert run_git(worktree, "rev-parse", "HEAD").strip() == tip
    assert run_git(worktree, "branch", "--show-current").strip() == "codewright/milestone-04"


def test_landing_is_refused_with_uncommitted_files_outside_files_no_commit_or_another_branch(repo: Path) -> None:
    worktree: Path = open_backend_stream(repo)
    assert main(["land", "4"]) == REFUSED
    write_file(worktree, "backend/new.txt", "new\n")
    assert main(["land", "4"]) == REFUSED
    commit_file(worktree, "backend/new.txt", "new\n")
    run_git(repo, "switch", "-qc", "other")
    assert main(["land", "4"]) == REFUSED
    run_git(repo, "switch", "-q", "main")
    commit_file(worktree, "frontend/page.txt", "changed\n")
    assert main(["land", "4"]) == REFUSED


def test_landing_keeps_the_uncommitted_files_of_the_main_checkout(repo: Path) -> None:
    worktree: Path = open_backend_stream(repo)
    commit_file(worktree, "backend/new.txt", "new\n")
    write_file(repo, "frontend/page.txt", "in progress\n")
    assert main(["land", "4"]) == LANDED
    assert (repo / "frontend/page.txt").read_text() == "in progress\n"


def test_closing_a_landed_stream_removes_its_worktree_and_branch(repo: Path) -> None:
    worktree: Path = open_backend_stream(repo)
    commit_file(worktree, "backend/new.txt", "new\n")
    assert main(["land", "4"]) == LANDED
    assert main(["close", "4"]) == 0
    assert not worktree.exists()
    assert run_git(repo, "branch", "--list", "codewright/*") == ""
    assert main(["check", "4"]) == REFUSED


@pytest.mark.parametrize("committed", [True, False])
def test_closing_keeps_unlanded_work_unless_told_to_discard_it(repo: Path, committed: bool) -> None:
    worktree: Path = open_backend_stream(repo)
    write = commit_file if committed else write_file
    write(worktree, "backend/new.txt", "new\n")
    assert main(["close", "4"]) == REFUSED
    assert worktree.is_dir()
    assert main(["close", "4", "--discard"]) == 0
    assert not worktree.exists()


@pytest.mark.parametrize("allowed", [0, 1])
def test_no_more_streams_open_than_the_config_allows(repo: Path, allowed: int, capsys: pytest.CaptureFixture[str]) -> None:
    write_config(repo, max_streams=allowed)
    exits: list[int] = [main(["open", "4", "--touches", "backend"]), main(["open", "5", "--touches", "frontend"])]
    assert exits.count(0) == allowed
    assert "max_streams" in capsys.readouterr().err


def test_an_extended_stream_may_change_the_added_path(repo: Path) -> None:
    worktree: Path = open_backend_stream(repo)
    write_file(worktree, "shared/new.txt", "new\n")
    assert main(["check", "4"]) == FAILED
    assert main(["extend", "4", "--touches", "shared"]) == 0
    assert main(["check", "4"]) == 0


def test_a_stream_is_not_extended_into_what_another_touches(repo: Path) -> None:
    worktree: Path = open_backend_stream(repo)
    assert main(["open", "5", "--touches", "frontend"]) == 0
    assert main(["extend", "4", "--touches", "frontend/page.txt"]) == REFUSED
    write_file(worktree, "frontend/page.txt", "changed\n")
    assert main(["check", "4"]) == FAILED
