from collections.abc import Callable
from pathlib import Path, PurePosixPath

from codewright_tools.review.added_comments import AddedComment, collect_added_comments
from codewright_tools.review.annotation_rule import check_no_unannotated_call_bindings
from codewright_tools.review.binding_rule import check_no_nested_calls_in_tests
from codewright_tools.review.changes import ChangedFile, collect_changed_files, collect_working_tree_files
from codewright_tools.review.comment_rules import check_commented_out_code, check_no_bug_story, check_no_consumer_named
from codewright_tools.review.commit_rules import (
    check_body_present,
    check_imperative_mood,
    check_no_plan_references,
    check_subject_length,
    check_subject_shape,
)
from codewright_tools.review.commits import Commit, load_commits, parse_commit_message
from codewright_tools.review.decision_reference_rule import check_no_decision_ids_in_files
from codewright_tools.review.decision_register import read_decision_ids
from codewright_tools.review.file_rules import (
    check_no_new_documentation,
    check_no_new_root_files,
    check_no_secret_files,
    report_size_budget,
)
from codewright_tools.review.findings import RuleResult
from codewright_tools.review.function_length_rule import check_no_oversized_test_functions
from codewright_tools.review.function_name_rule import check_no_misnamed_functions
from codewright_tools.review.git_access import split_range
from codewright_tools.review.inline_exception_rule import check_no_inline_exceptions
from codewright_tools.review.nested_container_rule import check_no_deeply_nested_containers
from codewright_tools.review.project_config import list_artifact_paths, read_project_config
from codewright_tools.review.python_rules import check_no_added_print, check_no_bare_verb_functions, check_no_new_unused_imports
from codewright_tools.review.review_input import ReviewInput

Rule = Callable[[ReviewInput], RuleResult]

PENDING_COMMIT_LABEL = "message"

COMMIT_RULES: tuple[Rule, ...] = (
    check_subject_length,
    check_subject_shape,
    check_imperative_mood,
    check_body_present,
    check_no_plan_references,
)

CONTENT_RULES: tuple[Rule, ...] = (
    check_no_added_print,
    check_commented_out_code,
    check_no_new_unused_imports,
    check_no_consumer_named,
    check_no_bug_story,
    check_no_decision_ids_in_files,
    check_no_bare_verb_functions,
    check_no_misnamed_functions,
    check_no_nested_calls_in_tests,
    check_no_unannotated_call_bindings,
    check_no_inline_exceptions,
    check_no_deeply_nested_containers,
    check_no_oversized_test_functions,
    check_no_secret_files,
    check_no_new_root_files,
    check_no_new_documentation,
    report_size_budget,
)

RULES: tuple[Rule, ...] = COMMIT_RULES + CONTENT_RULES


def build_review_input(
    range_spec: str, include_working_tree: bool, repo: Path, untracked_at_start: frozenset[str]
) -> ReviewInput:
    base, target = split_range(range_spec)
    commits: list[Commit] = load_commits(range_spec, repo)
    changed_files: list[ChangedFile] = collect_changed_files(base, target, repo)
    if include_working_tree:
        changed_files += collect_working_tree_files(repo, untracked_at_start)
    added_comments: list[AddedComment] = collect_added_comments(changed_files)
    config: dict[str, object] = read_project_config(repo)
    artifact_paths: frozenset[PurePosixPath] = list_artifact_paths(config)
    decision_ids: frozenset[str] = read_decision_ids(repo, config)
    return ReviewInput(commits, changed_files, added_comments, artifact_paths, decision_ids)


def run_review(
    range_spec: str, include_working_tree: bool, repo: Path, untracked_at_start: frozenset[str] = frozenset()
) -> list[RuleResult]:
    review: ReviewInput = build_review_input(range_spec, include_working_tree, repo, untracked_at_start)
    return [rule(review) for rule in RULES]


def run_message_review(message: str, directory: Path) -> list[RuleResult]:
    pending_commit: Commit = parse_commit_message(PENDING_COMMIT_LABEL, message)
    config: dict[str, object] = read_project_config(directory)
    decision_ids: frozenset[str] = read_decision_ids(directory, config)
    review: ReviewInput = ReviewInput([pending_commit], [], [], decision_ids=decision_ids)
    return [rule(review) for rule in COMMIT_RULES]
