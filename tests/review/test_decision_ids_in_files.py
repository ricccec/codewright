import json

from codewright_tools.review.findings import Verdict
from tests.review.conftest import CLEAN_MESSAGE, GitRepo, verdict_of

REGISTER_PATH = "docs/codewright/decisions.md"
REGISTER_TEXT = "# Decisions\n\n## D4 · Slugs are lowercase ASCII\n"


def write_config_and_register(repo: GitRepo) -> str:
    config: dict[str, object] = {"paths": {"decisions": REGISTER_PATH}}
    config_text: str = json.dumps(config)
    repo.write(".claude/codewright.json", config_text)
    repo.write(REGISTER_PATH, REGISTER_TEXT)
    return repo.commit("chore(codewright): add the register" + "\n\nThe workflow needs its register.")


def test_comment_citing_a_decision_id_fails(repo: GitRepo) -> None:
    base: str = write_config_and_register(repo)
    repo.write("service/src/slug.py", "# D4: slugs are lowercase\ndef build_slug(text: str) -> str:\n    return text.lower()\n")
    repo.commit(CLEAN_MESSAGE)
    assert verdict_of(repo.review_since(base), "A10") == Verdict.FAIL


def test_test_message_citing_a_decision_id_fails_in_any_language(repo: GitRepo) -> None:
    base: str = write_config_and_register(repo)
    repo.write("tests/slug.cpp", 'CHECK_MESSAGE(lower(s), "D4: the slug is lowercase");\n')
    repo.commit(CLEAN_MESSAGE)
    assert verdict_of(repo.review_since(base), "A10") == Verdict.FAIL


def test_id_shaped_word_not_in_the_register_passes(repo: GitRepo) -> None:
    base: str = write_config_and_register(repo)
    repo.write("service/src/memory.py", "WRAM_START = 0xD800  # bank D5 starts here\n")
    repo.commit(CLEAN_MESSAGE)
    assert verdict_of(repo.review_since(base), "A10") == Verdict.PASS


def test_register_and_other_artifacts_may_cite_ids(repo: GitRepo) -> None:
    base: str = write_config_and_register(repo)
    repo.write(REGISTER_PATH, REGISTER_TEXT + "\n## D5 · Supersedes D4 for titles\n")
    repo.write("service/src/title.py", "def build_title(text: str) -> str:\n    return text.title()\n")
    repo.commit(CLEAN_MESSAGE)
    assert verdict_of(repo.review_since(base), "A10") == Verdict.PASS


def test_rule_is_not_applicable_without_a_register(repo: GitRepo, base_sha: str) -> None:
    repo.write("service/src/slug.py", "# D4: slugs are lowercase\n")
    repo.commit(CLEAN_MESSAGE)
    assert verdict_of(repo.review_since(base_sha), "A10") == Verdict.NOT_APPLICABLE
