import argparse
import subprocess
import sys
from pathlib import Path

from codewright_tools.review.project_config import find_repository_root
from codewright_tools.review_copy.execution import ReviewRuns, run_review_commands
from codewright_tools.review_copy.project_commands import ProjectCommands, read_project_commands
from codewright_tools.review_copy.report import compute_exit_code, render_report
from codewright_tools.review_copy.request import CopyRequest, validate_request
from codewright_tools.review_copy.worktree import create_log_folder, create_review_copy, list_unnamed_changes

USAGE_ERROR_EXIT_CODE = 2


def parse_arguments(argv: list[str] | None) -> argparse.Namespace:
    parser: argparse.ArgumentParser = argparse.ArgumentParser(
        prog="codewright-review-copy",
        description="Build a clean copy of HEAD plus the files a report names, run the project's suites in it and the "
        "checker on the working tree, and report what each printed. Exit 1: a run failed. Exit 2: nothing ran.",
    )
    parser.add_argument("scratch", type=Path, help="folder to create for the copy")
    parser.add_argument("--copy", nargs="+", action="extend", default=[], metavar="PATH", help="added or changed files")
    parser.add_argument("--delete", nargs="+", action="extend", default=[], metavar="PATH", help="deleted files")
    parser.add_argument(
        "--link",
        nargs="+",
        action="extend",
        default=[],
        metavar="PATH",
        help="ignored paths the suites need, such as .venv, linked and not copied",
    )
    return parser.parse_args(argv)


def build_request(arguments: argparse.Namespace) -> CopyRequest:
    return CopyRequest(
        repo=find_repository_root(Path.cwd()),
        scratch=arguments.scratch.resolve(),
        copied=tuple(arguments.copy),
        deleted=tuple(arguments.delete),
        linked=tuple(arguments.link),
    )


def run_review_copy(request: CopyRequest) -> int:
    validate_request(request)
    commands: ProjectCommands = read_project_commands(request.repo)
    unnamed: list[str] = list_unnamed_changes(request)
    create_review_copy(request)
    log_folder: Path = create_log_folder(request.scratch)
    runs: ReviewRuns = run_review_commands(commands, request.repo, request.scratch, log_folder)
    print(render_report(request, runs, unnamed))
    return compute_exit_code(runs)


def main(argv: list[str] | None = None) -> int:
    request: CopyRequest = build_request(parse_arguments(argv))
    try:
        return run_review_copy(request)
    except subprocess.CalledProcessError as error:
        print(error.stderr, file=sys.stderr)
    except (ValueError, OSError) as error:
        print(error, file=sys.stderr)
    return USAGE_ERROR_EXIT_CODE


if __name__ == "__main__":
    sys.exit(main())
