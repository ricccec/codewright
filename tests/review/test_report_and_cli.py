from pathlib import Path

import pytest

from codewright_tools.review.__main__ import main
from codewright_tools.review.findings import RuleResult, Verdict
from codewright_tools.review.catalog import RULES
from codewright_tools.review.report import compute_exit_code, render_table
from codewright_tools.review.review_input import ReviewInput
from codewright_tools.review.rule_statements import RULE_STATEMENTS
from tests.review.conftest import CLEAN_MESSAGE, GOOD_BODY, GitRepo, verdict_of


def test_table_has_the_four_columns_and_escapes_pipes() -> None:
    table: str = render_table([RuleResult("C9", "Commits", Verdict.WARN, ("a | b",))])
    header, _, row = table.splitlines()
    assert header == "| rule | conventions section | verdict | evidence |"
    assert row == "| C9 | Commits | WARN | a \\| b |"


def test_a_known_rule_shows_what_it_requires_next_to_its_id() -> None:
    table: str = render_table([RuleResult("A8b", "General rules", Verdict.FAIL, ("notes.py",))])
    row: str = table.splitlines()[2]
    assert row == "| A8b no new file in the repository root | General rules | FAIL | notes.py |"


def test_every_rule_of_the_catalog_has_a_statement() -> None:
    empty_review: ReviewInput = ReviewInput([], [], [])
    rule_ids: set[str] = {rule(empty_review).rule_id for rule in RULES}
    assert rule_ids - RULE_STATEMENTS.keys() == set()


def test_long_evidence_is_truncated_with_a_count() -> None:
    evidence: tuple[str, ...] = tuple(f"item{n}" for n in range(30))
    assert "+18 more" in render_table([RuleResult("C9", "Commits", Verdict.WARN, evidence)])


@pytest.mark.parametrize(
    ("verdicts", "expected"),
    [
        ([Verdict.PASS, Verdict.WARN, Verdict.NOT_APPLICABLE], 0),
        ([Verdict.PASS, Verdict.FAIL], 1),
    ],
)
def test_exit_code_is_one_only_when_a_rule_fails(verdicts: list[Verdict], expected: int) -> None:
    results: list[RuleResult] = [RuleResult("X", "S", verdict, ("e",)) for verdict in verdicts]
    assert compute_exit_code(results) == expected


def test_cli_exits_one_on_a_failing_commit(repo: GitRepo, base_sha: str, monkeypatch, capsys) -> None:
    repo.commit("fix the greeting" + GOOD_BODY)
    monkeypatch.chdir(repo.path)
    assert main(["--range", f"{base_sha}..HEAD"]) == 1
    assert f"| C2 {RULE_STATEMENTS['C2']} | Commits | FAIL |" in capsys.readouterr().out


def test_cli_defaults_to_the_last_commit(repo: GitRepo, monkeypatch, capsys) -> None:
    repo.commit("fix(service): keep the greeting" + GOOD_BODY)
    monkeypatch.chdir(repo.path)
    assert main([]) == 0
    assert f"| C1 {RULE_STATEMENTS['C1']} | Commits | PASS | 1 commits checked |" in capsys.readouterr().out


def test_cli_rejects_a_malformed_range(repo: GitRepo, monkeypatch, capsys) -> None:
    monkeypatch.chdir(repo.path)
    assert main(["--range", "HEAD"]) == 2
    assert "expected a range" in capsys.readouterr().err


def test_working_tree_flag_adds_uncommitted_and_untracked_changes(repo: GitRepo, base_sha: str) -> None:
    repo.write("service/src/clean.py", "def build_greeting(n):\n    print(n)\n")
    repo.write("scratch.py", "x = 1\n")
    without: dict[str, RuleResult] = repo.review_since(f"{base_sha}", include_working_tree=False)
    with_tree: dict[str, RuleResult] = repo.review_since(f"{base_sha}", include_working_tree=True)
    assert verdict_of(without, "A8b") == Verdict.NOT_APPLICABLE
    assert verdict_of(with_tree, "A8b") == Verdict.FAIL
    assert verdict_of(with_tree, "A1") == Verdict.FAIL


def test_cli_skips_the_untracked_files_listed_in_the_snapshot_and_checks_the_rest(
    repo: GitRepo, tmp_path: Path, monkeypatch, capsys
) -> None:
    repo.write("adr_mapping.xlsx", "user's own file")
    repo.write("scratch.py", "x = 1\n")
    snapshot: Path = tmp_path / "untracked-at-start"
    snapshot.write_text("adr_mapping.xlsx\n", encoding="utf-8")
    monkeypatch.setenv("CODEWRIGHT_UNTRACKED_AT_START", str(snapshot))
    monkeypatch.chdir(repo.path)
    assert main(["--range", "HEAD..HEAD", "--working-tree"]) == 1
    root_row: str = next(line for line in capsys.readouterr().out.splitlines() if line.startswith("| A8b "))
    assert "scratch.py" in root_row
    assert "adr_mapping.xlsx" not in root_row


GIT_COMMENT_BLOCK = "\n# Please enter the commit message for your changes.\n# Lines starting with '#' will be ignored.\n"


def write_message_file(directory: Path, message: str) -> str:
    message_file: Path = directory / "COMMIT_EDITMSG"
    message_file.write_text(message, encoding="utf-8")
    return str(message_file)


def test_message_file_with_a_plan_reference_prints_only_the_failing_row(tmp_path: Path, capsys) -> None:
    path: str = write_message_file(tmp_path, "fix(service): keep the greeting\n\nThis is what steps 4 needs." + GIT_COMMENT_BLOCK)
    assert main(["--message-file", path]) == 1
    printed_rows: list[str] = capsys.readouterr().out.splitlines()[2:]
    assert len(printed_rows) == 1
    assert printed_rows[0].startswith(f"| C6 {RULE_STATEMENTS['C6']} | Commits | FAIL |")


def test_clean_message_file_prints_nothing_and_exits_zero(tmp_path: Path, capsys) -> None:
    path: str = write_message_file(tmp_path, CLEAN_MESSAGE + GIT_COMMENT_BLOCK)
    assert main(["--message-file", path]) == 0
    assert capsys.readouterr().out == ""


def test_git_comment_lines_do_not_count_as_a_body(tmp_path: Path, capsys) -> None:
    path: str = write_message_file(tmp_path, "fix(service): keep the greeting\n" + GIT_COMMENT_BLOCK)
    assert main(["--message-file", path]) == 0
    assert f"| C4 {RULE_STATEMENTS['C4']} | Commits | WARN | message has no body |" in capsys.readouterr().out
