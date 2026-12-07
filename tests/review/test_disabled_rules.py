import json
from pathlib import Path

from codewright_tools.review.__main__ import main
from codewright_tools.review.disabled_rules import DISABLED_EVIDENCE
from codewright_tools.review.rule_statements import RULE_STATEMENTS
from tests.review.conftest import GOOD_BODY, GitRepo

MISSHAPEN_SUBJECT = "fix the greeting"


def write_disabled_rules(repo: GitRepo, disabled: object) -> None:
    config_text: str = json.dumps({"checker_disable": disabled})
    repo.write(".claude/codewright.json", config_text)


def test_a_disabled_rule_is_reported_as_disabled_and_does_not_fail(repo: GitRepo, base_sha: str, monkeypatch, capsys) -> None:
    repo.commit(MISSHAPEN_SUBJECT + GOOD_BODY)
    write_disabled_rules(repo, ["C2"])
    monkeypatch.chdir(repo.path)
    assert main(["--range", f"{base_sha}..HEAD"]) == 0
    assert f"| C2 {RULE_STATEMENTS['C2']} | Commits | N/A | {DISABLED_EVIDENCE} |" in capsys.readouterr().out


def test_the_config_is_found_from_a_subdirectory(repo: GitRepo, base_sha: str, monkeypatch) -> None:
    repo.commit(MISSHAPEN_SUBJECT + GOOD_BODY)
    write_disabled_rules(repo, ["C2"])
    monkeypatch.chdir(repo.path / "service")
    assert main(["--range", f"{base_sha}..HEAD"]) == 0


def test_a_rule_left_enabled_still_fails(repo: GitRepo, base_sha: str, monkeypatch) -> None:
    repo.commit(MISSHAPEN_SUBJECT + GOOD_BODY)
    write_disabled_rules(repo, ["C1"])
    monkeypatch.chdir(repo.path)
    assert main(["--range", f"{base_sha}..HEAD"]) == 1


def test_a_disabled_rule_is_skipped_on_a_pending_message(repo: GitRepo, tmp_path: Path, monkeypatch, capsys) -> None:
    message_file: Path = tmp_path / "COMMIT_EDITMSG"
    message_file.write_text(MISSHAPEN_SUBJECT + GOOD_BODY, encoding="utf-8")
    write_disabled_rules(repo, ["C2"])
    monkeypatch.chdir(repo.path)
    assert main(["--message-file", str(message_file)]) == 0
    assert capsys.readouterr().out == ""


def test_a_pending_message_is_checked_outside_a_repository(tmp_path: Path, monkeypatch) -> None:
    message_file: Path = tmp_path / "COMMIT_EDITMSG"
    message_file.write_text("fix(service): keep the greeting" + GOOD_BODY, encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    assert main(["--message-file", str(message_file)]) == 0


def test_an_unknown_rule_id_is_a_usage_error_that_names_it(repo: GitRepo, monkeypatch, capsys) -> None:
    write_disabled_rules(repo, ["C2", "Z9"])
    monkeypatch.chdir(repo.path)
    assert main([]) == 2
    assert "unknown rules: Z9" in capsys.readouterr().err


def test_a_disabled_list_that_is_not_a_list_is_a_usage_error(repo: GitRepo, monkeypatch, capsys) -> None:
    write_disabled_rules(repo, "C2")
    monkeypatch.chdir(repo.path)
    assert main([]) == 2
    assert "must be a list of rule IDs" in capsys.readouterr().err
