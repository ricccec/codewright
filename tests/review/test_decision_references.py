import json
from pathlib import Path

import pytest

from codewright_tools.review.__main__ import main
from codewright_tools.review.findings import Verdict
from tests.review.conftest import GOOD_BODY, GitRepo, verdict_of

REGISTER_PATH = "docs/codewright/decisions.md"
REGISTER_TEXT = "# Decisions\n\n## D4 · Slugs are lowercase ASCII\n\nIn force.\n\n### **R12** · Reports are English\n"


def write_config_and_register(repo: GitRepo) -> None:
    config: dict[str, object] = {"paths": {"decisions": REGISTER_PATH}}
    config_text: str = json.dumps(config)
    repo.write(".claude/codewright.json", config_text)
    repo.write(REGISTER_PATH, REGISTER_TEXT)


def test_message_citing_a_register_decision_id_fails(repo: GitRepo, base_sha: str) -> None:
    write_config_and_register(repo)
    repo.commit("fix(slug): lowercase the slug" + "\n\nAs D4 requires, the slug was mixed case.")
    assert verdict_of(repo.review_since(base_sha), "C6") == Verdict.FAIL


def test_bold_heading_id_is_read_from_the_register(repo: GitRepo, base_sha: str) -> None:
    write_config_and_register(repo)
    repo.commit("fix(report): write the report in English" + "\n\nR12 says so, and readers were lost.")
    assert verdict_of(repo.review_since(base_sha), "C6") == Verdict.FAIL


def test_id_shaped_word_not_in_the_register_passes(repo: GitRepo, base_sha: str) -> None:
    write_config_and_register(repo)
    repo.commit("fix(memory): move the buffer" + "\n\nThe buffer overlapped D800 and D5, corrupting saves.")
    assert verdict_of(repo.review_since(base_sha), "C6") == Verdict.PASS


def test_message_without_a_register_passes(repo: GitRepo, base_sha: str) -> None:
    repo.commit("fix(slug): lowercase the slug" + "\n\nAs D4 requires, the slug was mixed case.")
    assert verdict_of(repo.review_since(base_sha), "C6") == Verdict.PASS


def test_message_file_citing_a_decision_id_fails(repo: GitRepo, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    write_config_and_register(repo)
    monkeypatch.chdir(repo.path)
    message_file: Path = tmp_path / "COMMIT_EDITMSG"
    message_file.write_text("fix(slug): lowercase the slug" + GOOD_BODY + " See D4.", encoding="utf-8")
    assert main(["--message-file", str(message_file)]) != 0
