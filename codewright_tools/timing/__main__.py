import argparse
import os
import sys
from datetime import datetime
from pathlib import Path

from codewright_tools.timing.activity import load_suites_pattern
from codewright_tools.timing.report import render_report
from codewright_tools.timing.tally import TimeTally, tally_session
from codewright_tools.timing.transcripts import NoTranscriptError, Transcript, find_session_transcripts, parse_moment

SESSION_VARIABLE = "CLAUDE_CODE_SESSION_ID"
CONFIG_FOLDER_VARIABLE = "CLAUDE_CONFIG_DIR"
DEFAULT_CONFIG_FOLDER = Path.home() / ".claude"


def parse_moment_with_offset(text: str) -> datetime:
    moment: datetime = parse_moment(text)
    return moment if moment.tzinfo else moment.astimezone()


def parse_arguments(argv: list[str] | None) -> argparse.Namespace:
    parser: argparse.ArgumentParser = argparse.ArgumentParser(
        prog="codewright-time",
        description="Show what a session's lead and roles spent their time on, and whether one kind of command stands out.",
    )
    parser.add_argument("--since", type=parse_moment_with_offset, help="count only what came after this ISO time")
    parser.add_argument("--session", default=os.environ.get(SESSION_VARIABLE, ""), help="default: the current session")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    arguments: argparse.Namespace = parse_arguments(argv)
    config_folder: Path = Path(os.environ.get(CONFIG_FOLDER_VARIABLE) or DEFAULT_CONFIG_FOLDER)
    try:
        if not arguments.session:
            raise NoTranscriptError(f"{SESSION_VARIABLE} is not set")
        transcripts: list[Transcript] = find_session_transcripts(config_folder, arguments.session)
        tally: TimeTally = tally_session(transcripts, load_suites_pattern(Path.cwd()), arguments.since)
    except (NoTranscriptError, OSError, ValueError, KeyError, TypeError, AttributeError) as problem:
        print(f"NO TIMING: the transcripts could not be read ({type(problem).__name__}: {problem})")
        return 0
    print(render_report(tally))
    return 0


if __name__ == "__main__":
    sys.exit(main())
