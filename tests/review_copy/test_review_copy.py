import json
import subprocess
import sys
from pathlib import Path

import pytest

from codewright_tools.review_copy.__main__ import main

RUN_TESTS = f"{sys.executable} -m unittest discover -s tests"
CLEAN_CHECKER = "echo '| A1 | PASS |'"
ADD_SOURCE = "def add(a, b):\n    return a + b\n"
ADD_TEST = (
    "import sys\nimport unittest\nsys.path.insert(0, 'src')\nfrom calc import add\n\n\n"
    "class AddTest(unittest.TestCase):\n    def test_add(self):\n        self.assertEqual(add(1, 2), 3)\n"
)


def run_git(repo: Path, *arguments: str) -> str:
    identity: list[str] = ["-c", "user.name=t", "-c", "user.email=t@example.com"]
    return subprocess.run(["git", *identity, *arguments], cwd=repo, capture_output=True, text=True, check=True).stdout


def write_file(repo: Path, relative: str, text: str) -> None:
    (repo / relative).parent.mkdir(parents=True, exist_ok=True)
    (repo / relative).write_text(text, encoding="utf-8")


def write_config(repo: Path, **settings: object) -> None:
    config: dict[str, object] = {"suites": RUN_TESTS, "checker": CLEAN_CHECKER, **settings}
    config_text: str = json.dumps(config)
    write_file(repo, ".claude/codewright.json", config_text)


@pytest.fixture
def repo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    root: Path = tmp_path / "repo"
    root.mkdir()
    run_git(root, "init", "-q")
    write_file(root, "src/calc.py", ADD_SOURCE)
    write_file(root, "src/old.py", "OLD = 1\n")
    write_file(root, "tests/test_calc.py", ADD_TEST)
    write_file(root, ".gitignore", ".venv/\n.claude/\n__pycache__/\n")
    write_config(root)
    run_git(root, "add", "-A")
    run_git(root, "commit", "-qm", "chore: start")
    monkeypatch.chdir(root)
    monkeypatch.delenv("CODEWRIGHT_CONFIG", raising=False)
    return root


@pytest.fixture
def scratch(tmp_path: Path) -> Path:
    return tmp_path / "copy"


def test_a_passing_copy_holds_the_named_files_and_exits_zero(
    repo: Path, scratch: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write_file(repo, "src/new.py", "NEW = 1\n")
    assert main([str(scratch), "--copy", "src/new.py"]) == 0
    assert (scratch / "src/new.py").read_text() == "NEW = 1\n"
    output: str = capsys.readouterr().out
    assert "Suite 1: exit 0" in output
    assert "OK" in output
    assert "not named: none" in output


def test_a_failing_suite_exits_one_and_shows_its_failure(
    repo: Path, scratch: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write_file(repo, "src/calc.py", ADD_SOURCE.replace("+", "-"))
    assert main([str(scratch), "--copy", "src/calc.py"]) == 1
    assert "AssertionError: -1 != 3" in capsys.readouterr().out


def test_a_file_the_list_forgot_is_reported_and_missing_from_the_copy(
    repo: Path, scratch: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write_file(repo, "src/helper.py", "ONE = 1\n")
    write_file(repo, "src/calc.py", "from helper import ONE\n" + ADD_SOURCE)
    assert main([str(scratch), "--copy", "src/calc.py"]) == 1
    output: str = capsys.readouterr().out
    assert "- src/helper.py" in output
    assert "No module named 'helper'" in output


def test_a_deleted_file_is_gone_from_the_copy(repo: Path, scratch: Path) -> None:
    (repo / "src/old.py").unlink()
    assert main([str(scratch), "--delete", "src/old.py"]) == 0
    assert not (scratch / "src/old.py").exists()


def test_the_copy_index_equals_the_commit_of_the_same_files_despite_links_and_suite_output(
    repo: Path, scratch: Path
) -> None:
    write_file(repo, ".venv/marker", "x")
    write_config(repo, suites="cat .venv/marker && touch leftover.txt")
    write_file(repo, "src/new [1].py", "NEW = 1\n")
    (repo / "src/old.py").unlink()
    assert main([str(scratch), "--copy", "src/new [1].py", "--delete", "src/old.py", "--link", ".venv"]) == 0
    run_git(repo, "add", "-A")
    run_git(repo, "commit", "-qm", "feat: same files")
    commit: str = run_git(repo, "rev-parse", "HEAD").strip()
    assert run_git(scratch, "diff", "--cached", "--name-only", commit) == ""


def test_every_suite_of_a_list_runs_and_one_failure_is_enough_to_exit_one(
    repo: Path, scratch: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write_config(repo, suites=["echo first; exit 3", "echo second"])
    assert main([str(scratch)]) == 1
    output: str = capsys.readouterr().out
    assert "Suite 1: exit 3" in output
    assert "Suite 2: exit 0" in output


def test_the_suites_of_a_list_run_at_the_same_time(repo: Path, scratch: Path) -> None:
    wait_for_other: str = "touch {own}; for _ in $(seq 100); do [ -f {other} ] && exit 0; sleep 0.1; done; exit 1"
    write_config(repo, suites=[wait_for_other.format(own="a", other="b"), wait_for_other.format(own="b", other="a")])
    assert main([str(scratch)]) == 0


def test_the_checker_runs_on_the_working_tree_and_only_its_failures_are_shown(
    repo: Path, scratch: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write_file(repo, "unlisted.txt", "x")
    write_file(repo, "check.sh", "echo '| A1 | PASS |'\n[ -f unlisted.txt ] && echo '| A2 | FAIL |'\nexit 1\n")
    write_config(repo, checker="sh check.sh")
    assert main([str(scratch)]) == 1
    output: str = capsys.readouterr().out
    assert "| A2 | FAIL |" in output
    assert "| A1 | PASS |" not in output


def test_a_checker_that_fails_without_a_fail_line_shows_its_last_lines(
    repo: Path, scratch: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write_file(repo, "check.sh", "echo 'src/calc.py:1: bad import'\nexit 1\n")
    write_config(repo, checker="sh check.sh")
    assert main([str(scratch)]) == 1
    assert "src/calc.py:1: bad import" in capsys.readouterr().out


def test_the_working_tree_and_its_index_stay_as_they_were(repo: Path, scratch: Path) -> None:
    write_file(repo, "src/calc.py", ADD_SOURCE + "\n")
    write_file(repo, "src/new.py", "NEW = 1\n")
    before: str = run_git(repo, "status", "--porcelain")
    main([str(scratch), "--copy", "src/calc.py", "src/new.py"])
    assert run_git(repo, "status", "--porcelain") == before


def test_removing_the_copy_removes_its_logs(repo: Path, scratch: Path) -> None:
    main([str(scratch)])
    assert list((repo / ".git").rglob("suite-1.log"))
    run_git(repo, "worktree", "remove", "--force", str(scratch))
    assert not list((repo / ".git").rglob("suite-1.log"))


@pytest.mark.parametrize(
    ("arguments", "message"),
    [
        (["--copy", "src/absent.py"], "not a file in the working tree"),
        (["--copy", "../outside.py"], "relative to the repository root"),
        (["--copy", "/etc/hosts"], "relative to the repository root"),
        (["--delete", "src/old.py"], "still in the working tree"),
        (["--link", ".venv"], "does not exist"),
    ],
)
def test_a_list_that_does_not_match_the_working_tree_runs_nothing(
    repo: Path, scratch: Path, capsys: pytest.CaptureFixture[str], arguments: list[str], message: str
) -> None:
    assert main([str(scratch), *arguments]) == 2
    assert message in capsys.readouterr().err
    assert not scratch.exists()


def test_a_named_file_git_ignores_runs_nothing_and_leaves_no_copy(
    repo: Path, scratch: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    write_file(repo, ".venv/marker", "x")
    assert main([str(scratch), "--copy", ".venv/marker"]) == 2
    assert "ignored" in capsys.readouterr().err
    assert not scratch.exists()


@pytest.mark.parametrize(
    ("settings", "message"),
    [
        ({"repositories": ["../sibling"]}, "repositories"),
        ({"suites": None}, "suites must be"),
        ({"suites": []}, "suites must be"),
        ({"suites": ["true", 3]}, "suites must be"),
        ({"checker": None}, "checker must be"),
    ],
)
def test_a_config_the_tool_cannot_use_runs_nothing(
    repo: Path, scratch: Path, capsys: pytest.CaptureFixture[str], settings: dict[str, object], message: str
) -> None:
    write_config(repo, **settings)
    assert main([str(scratch)]) == 2
    assert message in capsys.readouterr().err
    assert not scratch.exists()
