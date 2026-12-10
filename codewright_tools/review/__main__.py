import argparse
import os
import subprocess
import sys
from pathlib import Path

from codewright_tools.review.catalog import run_message_review, run_review
from codewright_tools.review.commits import strip_git_comment_lines
from codewright_tools.review.disabled_rules import load_disabled_rule_ids, mark_disabled_rules
from codewright_tools.review.findings import RuleResult
from codewright_tools.review.git_access import UTF8
from codewright_tools.review.report import compute_exit_code, keep_findings, render_table

DEFAULT_RANGE = "HEAD~1..HEAD"
USAGE_ERROR_EXIT_CODE = 2
UNTRACKED_SNAPSHOT_VARIABLE = "CODEWRIGHT_UNTRACKED_AT_START"


def parse_arguments(argv: list[str] | None) -> argparse.Namespace:
    parser: argparse.ArgumentParser = argparse.ArgumentParser(
        prog="codewright-check",
        description="Check the machine-checkable rules of the codewright conventions and commit rules against a commit range.",
    )
    parser.add_argument("--range", dest="range_spec", default=DEFAULT_RANGE, help="A..B, default HEAD~1..HEAD")
    parser.add_argument("--working-tree", action="store_true", help="also check uncommitted and untracked changes")
    parser.add_argument(
        "--message-file",
        help="check only the commit rules on a message not yet committed (the commit-msg hook), printing findings only",
    )
    return parser.parse_args(argv)


def read_untracked_at_start() -> frozenset[str]:
    snapshot_path: str | None = os.environ.get(UNTRACKED_SNAPSHOT_VARIABLE)
    if not snapshot_path:
        return frozenset()
    return frozenset(Path(snapshot_path).read_text(encoding=UTF8).splitlines())


def run_requested_review(arguments: argparse.Namespace) -> list[RuleResult]:
    if arguments.message_file:
        message: str = Path(arguments.message_file).read_text(encoding=UTF8)
        return run_message_review(strip_git_comment_lines(message), Path.cwd())
    untracked_at_start: frozenset[str] = read_untracked_at_start()
    return run_review(arguments.range_spec, arguments.working_tree, Path.cwd(), untracked_at_start)


def main(argv: list[str] | None = None) -> int:
    arguments: argparse.Namespace = parse_arguments(argv)
    try:
        disabled_rule_ids: frozenset[str] = load_disabled_rule_ids(Path.cwd())
        checked: list[RuleResult] = run_requested_review(arguments)
    except ValueError as error:
        print(error, file=sys.stderr)
        return USAGE_ERROR_EXIT_CODE
    except subprocess.CalledProcessError as error:
        print(error.stderr, file=sys.stderr)
        return USAGE_ERROR_EXIT_CODE
    results: list[RuleResult] = mark_disabled_rules(checked, disabled_rule_ids)
    shown: list[RuleResult] = keep_findings(results) if arguments.message_file else results
    if shown:
        print(render_table(shown))
    return compute_exit_code(results)


if __name__ == "__main__":
    sys.exit(main())
