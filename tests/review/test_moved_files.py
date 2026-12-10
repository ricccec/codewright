from codewright_tools.review.findings import RuleResult, Verdict
from tests.review.conftest import GOOD_BODY, GitRepo, verdict_of

BARE_VERB_SOURCE = "def process(items: list[int]) -> int:\n    return len(items)\n" + "".join(
    f"\n\ndef count_items_{index}(items: list[int]) -> int:\n    return len(items) + {index}\n" for index in range(8)
)
OLD_PATH = "service/src/legacy.py"
NEW_PATH = "service/src/moved/legacy.py"


def commit_file_with_bare_verb(repo: GitRepo) -> str:
    repo.write(OLD_PATH, BARE_VERB_SOURCE)
    return repo.commit("feat(service): add the legacy counter" + GOOD_BODY)


def move_without_git(repo: GitRepo) -> None:
    content: str = (repo.path / OLD_PATH).read_text(encoding="utf-8")
    (repo.path / OLD_PATH).unlink()
    repo.write(NEW_PATH, content)


def test_file_moved_without_git_mv_is_not_checked_as_new_code(repo: GitRepo) -> None:
    head: str = commit_file_with_bare_verb(repo)
    move_without_git(repo)
    assert verdict_of(repo.review_since(head, include_working_tree=True), "A6") == Verdict.PASS


def test_moved_file_still_checks_lines_changed_after_the_move(repo: GitRepo) -> None:
    head: str = commit_file_with_bare_verb(repo)
    move_without_git(repo)
    moved_source: str = BARE_VERB_SOURCE + "\n\ndef handle(items: list[int]) -> int:\n    return sum(items)\n"
    repo.write(NEW_PATH, moved_source)
    results: dict[str, RuleResult] = repo.review_since(head, include_working_tree=True)
    assert verdict_of(results, "A6") == Verdict.FAIL
    assert "process" not in " ".join(results["A6"].evidence)


def test_untracked_new_file_is_still_checked_in_full(repo: GitRepo) -> None:
    head: str = repo.run_git("rev-parse", "HEAD")
    repo.write(NEW_PATH, BARE_VERB_SOURCE)
    assert verdict_of(repo.review_since(head, include_working_tree=True), "A6") == Verdict.FAIL


def test_review_leaves_the_real_index_untouched(repo: GitRepo) -> None:
    head: str = commit_file_with_bare_verb(repo)
    move_without_git(repo)
    status_before: str = repo.run_git("status", "--porcelain")
    repo.review_since(head, include_working_tree=True)
    assert repo.run_git("status", "--porcelain") == status_before
