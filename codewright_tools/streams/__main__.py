import argparse
import subprocess
import sys
from pathlib import Path

from codewright_tools.review.project_config import find_repository_root
from codewright_tools.streams.closing import close_stream
from codewright_tools.streams.extension import extend_stream
from codewright_tools.streams.landing import Landing, land_stream
from codewright_tools.streams.opening import open_stream
from codewright_tools.streams.registry import Stream, StreamError, find_open_stream, list_open_streams, normalize_milestone
from codewright_tools.streams.report import format_landing, format_outside_paths, format_stream, format_trial
from codewright_tools.streams.touched_paths import list_paths_outside_touches
from codewright_tools.streams.trial import Trial, run_trial

FAILED_CHECK_EXIT_CODE = 1
REFUSED_EXIT_CODE = 2


def parse_milestone(text: str) -> str:
    try:
        return normalize_milestone(text)
    except StreamError as error:
        raise argparse.ArgumentTypeError(str(error)) from error


def parse_arguments(argv: list[str] | None) -> argparse.Namespace:
    parser: argparse.ArgumentParser = argparse.ArgumentParser(
        prog="codewright-stream",
        description="Build a milestone in a stream: a worktree and a branch of its own, landed on the branch it "
        "started from. Exit 1: a check or a run failed. Exit 2: the command was refused and changed nothing.",
    )
    actions = parser.add_subparsers(dest="action", required=True)
    actions.add_parser("list", help="show the open streams")
    trial = actions.add_parser("trial", help="run the suites in one worktree, then in two at once, then with a file broken")
    trial.add_argument("--break", dest="broken_path", required=True, metavar="PATH", help="a source file the suites cannot pass without")
    opening = actions.add_parser("open", help="create a milestone's stream from the current commit")
    opening.add_argument("milestone", type=parse_milestone)
    opening.add_argument("--touches", nargs="+", required=True, metavar="PATH", help="the only paths the milestone may change")
    extension = actions.add_parser("extend", help="let an open stream change more paths")
    extension.add_argument("milestone", type=parse_milestone)
    extension.add_argument("--touches", nargs="+", required=True, metavar="PATH", help="the paths to add")
    check = actions.add_parser("check", help="list the files the stream changed outside what it touches")
    check.add_argument("milestone", type=parse_milestone)
    landing = actions.add_parser("land", help="rebase the stream on its target, run the suites and checker, fast-forward")
    landing.add_argument("milestone", type=parse_milestone)
    closing = actions.add_parser("close", help="remove a landed stream's worktree and branch")
    closing.add_argument("milestone", type=parse_milestone)
    closing.add_argument("--discard", action="store_true", help="also drop work that has not landed")
    return parser.parse_args(argv)


def run_list(checkout: Path) -> int:
    streams: list[Stream] = list_open_streams(checkout)
    print("\n".join(format_stream(stream) for stream in streams) or "no open stream")
    return 0


def run_check(stream: Stream) -> int:
    outside: list[str] = list_paths_outside_touches(stream)
    print(format_outside_paths(stream, outside))
    return FAILED_CHECK_EXIT_CODE if outside else 0


def run_land(stream: Stream) -> int:
    landing: Landing = land_stream(stream)
    print(format_landing(stream, landing))
    return 0 if landing.landed else FAILED_CHECK_EXIT_CODE


def run_side_by_side_trial(broken_path: str, checkout: Path) -> int:
    trial: Trial = run_trial(broken_path, checkout)
    print(format_trial(trial))
    return 0 if trial.succeeded else FAILED_CHECK_EXIT_CODE


def run_close(stream: Stream, discard: bool) -> int:
    close_stream(stream, discard)
    print(f"{stream.name}: closed")
    return 0


def run_action(arguments: argparse.Namespace, checkout: Path) -> int:
    if arguments.action == "list":
        return run_list(checkout)
    if arguments.action == "trial":
        return run_side_by_side_trial(arguments.broken_path, checkout)
    if arguments.action == "open":
        print(format_stream(open_stream(arguments.milestone, arguments.touches, checkout)))
        return 0
    stream: Stream = find_open_stream(arguments.milestone, checkout)
    if arguments.action == "extend":
        print(format_stream(extend_stream(stream, arguments.touches)))
        return 0
    if arguments.action == "check":
        return run_check(stream)
    if arguments.action == "land":
        return run_land(stream)
    return run_close(stream, arguments.discard)


def main(argv: list[str] | None = None) -> int:
    arguments: argparse.Namespace = parse_arguments(argv)
    try:
        return run_action(arguments, find_repository_root(Path.cwd()))
    except subprocess.CalledProcessError as error:
        print(error.stderr, file=sys.stderr)
    except (ValueError, OSError) as error:
        print(error, file=sys.stderr)
    return REFUSED_EXIT_CODE


if __name__ == "__main__":
    sys.exit(main())
