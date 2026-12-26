import json

import pytest

from codewright_tools.review.findings import Verdict
from tests.review.conftest import GOOD_BODY, GitRepo, verdict_of

DOC_LAYOUT_PATHS: dict[str, str] = {
    "master_plan": "doc/codewright/plan.md",
    "decisions": "doc/codewright/decisions.md",
    "status": "doc/codewright/status.md",
    "backlog": "doc/codewright/backlog.md",
    "design": "doc/codewright/design.md",
    "plans": "doc/codewright/reviews/plans",
    "reviews": "doc/codewright/reviews",
}


def write_config_paths(repo: GitRepo, paths: object) -> None:
    config_text: str = json.dumps({"paths": paths})
    repo.write(".claude/codewright.json", config_text)


def test_artifacts_written_where_the_config_says_are_not_documentation_outside_docs(repo: GitRepo, base_sha: str) -> None:
    write_config_paths(repo, DOC_LAYOUT_PATHS)
    repo.write("doc/codewright/status.md", "# status\n")
    repo.write("doc/codewright/backlog.md", "# backlog\n")
    repo.write("doc/codewright/design.md", "# design\n")
    repo.write("doc/codewright/reviews/2026-12-07-baseline.md", "# baseline\n")
    repo.write("doc/codewright/reviews/plans/step-01-plan.md", "# plan\n")
    repo.commit("docs(workflow): add the status page and the baseline review" + GOOD_BODY)
    assert verdict_of(repo.review_since(base_sha), "A8c") == Verdict.PASS


def test_markdown_beside_the_artifact_folders_is_still_documentation(repo: GitRepo, base_sha: str) -> None:
    write_config_paths(repo, DOC_LAYOUT_PATHS)
    repo.write("doc/edit-mode-spec.md", "# spec\n")
    repo.commit("docs(editor): add the edit mode spec" + GOOD_BODY)
    assert verdict_of(repo.review_since(base_sha), "A8c") == Verdict.WARN


def test_an_artifact_at_the_repository_root_does_not_allow_markdown_at_the_root(repo: GitRepo, base_sha: str) -> None:
    write_config_paths(repo, {"status": "status.md"})
    repo.write("NOTES.md", "# notes\n")
    repo.commit("docs(service): add notes" + GOOD_BODY)
    assert verdict_of(repo.review_since(base_sha), "A8c") == Verdict.WARN


def test_an_artifact_folder_counts_for_uncommitted_files_too(repo: GitRepo, base_sha: str) -> None:
    write_config_paths(repo, DOC_LAYOUT_PATHS)
    repo.commit("chore(workflow): add the codewright config" + GOOD_BODY)
    repo.write("doc/codewright/decisions.md", "# decisions\n")
    assert verdict_of(repo.review_since(base_sha, include_working_tree=True), "A8c") == Verdict.PASS


def test_paths_that_are_not_an_object_stop_the_review(repo: GitRepo, base_sha: str) -> None:
    write_config_paths(repo, ["doc/codewright"])
    repo.commit("chore(workflow): add the codewright config" + GOOD_BODY)
    with pytest.raises(ValueError, match="paths must be an object"):
        repo.review_since(base_sha)
