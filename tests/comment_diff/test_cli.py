import subprocess
from pathlib import Path

import pytest

from codewright_tools.comment_diff.__main__ import BROKEN_EXIT_CODE, HOLDING_EXIT_CODE, main

BEFORE = '"""Il modulo."""\n\n\ndef f() -> int:\n    # un commento\n    return 1\n'
AFTER = '"""The module."""\n\n\ndef f() -> int:\n    # a comment\n    return 1\n'


def run_git(repo: Path, *arguments: str) -> None:
    subprocess.run(["git", *arguments], cwd=repo, check=True, capture_output=True)


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    run_git(tmp_path, "init", "-q")
    run_git(tmp_path, "config", "user.email", "t@example.invalid")
    run_git(tmp_path, "config", "user.name", "t")
    (tmp_path / "pkg").mkdir()
    (tmp_path / "pkg" / "module.py").write_text(BEFORE, encoding="utf-8")
    (tmp_path / "notes.txt").write_text("one\n", encoding="utf-8")
    run_git(tmp_path, "add", "-A")
    run_git(tmp_path, "commit", "-q", "-m", "start")
    return tmp_path


def test_a_translation_exits_zero(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """
      - A working tree in which only prose changed
        - exits zero and reports one file that holds
    """

    (repo / "pkg" / "module.py").write_text(AFTER, encoding="utf-8")

    code: int = main(["--repo", str(repo), "pkg/"])

    assert code == HOLDING_EXIT_CODE
    assert "1 files changed: 1 hold (0 with code on other lines), 0 fail" in capsys.readouterr().out


def test_a_changed_line_of_code_exits_one_and_names_the_file(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """
      - A working tree in which a `return 1` became `return 2`
        - exits one and prints FAIL with the path
    """

    (repo / "pkg" / "module.py").write_text(AFTER.replace("return 1", "return 2"), encoding="utf-8")

    code: int = main(["--repo", str(repo)])

    assert code == BROKEN_EXIT_CODE
    assert "FAIL pkg/module.py: the code changed" in capsys.readouterr().out


def test_a_file_outside_the_prefixes_fails(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """
      - A change to a file outside the paths of the change
        - exits one and says the file is outside
    """

    (repo / "pkg" / "module.py").write_text(AFTER, encoding="utf-8")

    code: int = main(["--repo", str(repo), "other/"])

    assert code == BROKEN_EXIT_CODE
    assert "outside the paths of the change" in capsys.readouterr().out


def test_a_file_that_is_not_python_fails_unless_allowed(repo: Path) -> None:
    """
      - A changed text file
        - fails
        - holds when named with --allow
    """

    (repo / "notes.txt").write_text("two\n", encoding="utf-8")

    assert main(["--repo", str(repo)]) == BROKEN_EXIT_CODE
    assert main(["--repo", str(repo), "--allow", "notes.txt"]) == HOLDING_EXIT_CODE


def test_a_deleted_file_fails(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """
      - A file removed from the working tree
        - exits one: the change is not only prose
    """

    (repo / "pkg" / "module.py").unlink()

    code: int = main(["--repo", str(repo)])

    assert code == BROKEN_EXIT_CODE
    assert "the file is not modified (git status D)" in capsys.readouterr().out


def test_a_translation_that_moves_the_code_is_reported_as_moved(repo: Path, capsys: pytest.CaptureFixture[str]) -> None:
    """
      - A translation whose header took one more line
        - exits zero
        - prints MOVED for the file
    """

    longer: str = AFTER.replace('"""The module."""', '"""The module,\nin two lines."""')
    (repo / "pkg" / "module.py").write_text(longer, encoding="utf-8")

    code: int = main(["--repo", str(repo)])

    assert code == HOLDING_EXIT_CODE
    assert "MOVED pkg/module.py" in capsys.readouterr().out


def test_a_byte_order_mark_added_to_a_file_fails(repo: Path) -> None:
    """
      - A translated file that gained a byte-order mark
        - exits one
    """

    (repo / "pkg" / "module.py").write_bytes(b"\xef\xbb\xbf" + AFTER.encode("utf-8"))

    assert main(["--repo", str(repo)]) == BROKEN_EXIT_CODE
