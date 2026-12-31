import argparse
import json
import subprocess
import sys
from pathlib import Path

from codewright_tools.history.adding import add_milestone
from codewright_tools.history.history_file import MilestoneRecord, read_name
from codewright_tools.history.importing import import_milestones
from codewright_tools.history.milestone_names import MilestoneName, parse_milestone_name
from codewright_tools.review.project_config import find_main_checkout
from codewright_tools.streams.registry import StreamError, normalize_milestone
from codewright_tools.timing.session_options import add_session_option, find_config_folder
from codewright_tools.timing.transcripts import NoTranscriptError, parse_moment_with_offset

REFUSED_EXIT_CODE = 2


def parse_milestone(text: str) -> str:
    try:
        return normalize_milestone(text)
    except StreamError as error:
        raise argparse.ArgumentTypeError(str(error)) from error


def parse_unfinished(text: str) -> MilestoneName:
    try:
        return parse_milestone_name(text)
    except ValueError as error:
        raise argparse.ArgumentTypeError(str(error)) from error


def parse_arguments(argv: list[str] | None) -> argparse.Namespace:
    parser: argparse.ArgumentParser = argparse.ArgumentParser(
        prog="codewright-history",
        description="Keep one line per finished milestone: its time, tokens, FIX rounds, commits, findings and notes. "
        "Exit 2: the command was refused and wrote nothing.",
    )
    actions = parser.add_subparsers(dest="action", required=True)
    adding = actions.add_parser("add", help="record a milestone that has just finished")
    adding.add_argument("milestone", type=parse_milestone)
    adding.add_argument("--since", type=parse_moment_with_offset, required=True, help="when its first stage started, an ISO time")
    adding.add_argument("--facts", type=Path, required=True, help="a JSON file: title, profile, commits, findings, notes")
    importing = actions.add_parser("import", help="record the milestones finished before, from the transcripts left")
    importing.add_argument(
        "--except",
        dest="unfinished",
        nargs="*",
        type=parse_unfinished,
        default=[],
        metavar="MILESTONE",
        help="those still under way: 5, or stage-3-5 when the plan numbers its milestones anew in each stage",
    )
    for action in (adding, importing):
        add_session_option(action)
    return parser.parse_args(argv)


def format_import(path: Path, imported: list[MilestoneRecord]) -> str:
    names: str = ", ".join(str(read_name(record)) for record in imported) or "none"
    return f"IMPORTED {len(imported)} milestones into {path}: {names}"


def main(argv: list[str] | None = None) -> int:
    arguments: argparse.Namespace = parse_arguments(argv)
    checkout: Path = find_main_checkout(Path.cwd())
    config_folder: Path = find_config_folder()
    try:
        if arguments.action == "import":
            path, imported = import_milestones(arguments.unfinished, checkout, config_folder, arguments.session)
            print(format_import(path, imported))
            return 0
        path, record = add_milestone(
            arguments.milestone, arguments.since, arguments.facts, checkout, config_folder, arguments.session
        )
    except (NoTranscriptError, OSError, ValueError, subprocess.CalledProcessError) as problem:
        print(f"REFUSED: {problem}")
        return REFUSED_EXIT_CODE
    print(f"ADDED to {path}:\n{json.dumps(record, ensure_ascii=False, indent=2)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
