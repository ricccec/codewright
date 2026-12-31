import argparse
import sys
from pathlib import Path

from codewright_tools.timing.activity import load_suites_pattern
from codewright_tools.timing.report import render_report
from codewright_tools.timing.session_options import SESSION_VARIABLE, add_session_option, find_config_folder
from codewright_tools.timing.tally import TimeTally, tally_session
from codewright_tools.timing.transcripts import NoTranscriptError, Transcript, find_session_transcripts, parse_moment_with_offset


def parse_arguments(argv: list[str] | None) -> argparse.Namespace:
    parser: argparse.ArgumentParser = argparse.ArgumentParser(
        prog="codewright-time",
        description="Show what a session's lead and roles spent their time on, and whether one kind of command stands out.",
    )
    parser.add_argument("--since", type=parse_moment_with_offset, help="count only what came after this ISO time")
    add_session_option(parser)
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    arguments: argparse.Namespace = parse_arguments(argv)
    try:
        if not arguments.session:
            raise NoTranscriptError(f"{SESSION_VARIABLE} is not set")
        transcripts: list[Transcript] = find_session_transcripts(find_config_folder(), arguments.session)
        tally: TimeTally = tally_session(transcripts, load_suites_pattern(Path.cwd()), arguments.since)
    except (NoTranscriptError, OSError, ValueError, KeyError, TypeError, AttributeError) as problem:
        print(f"NO TIMING: the transcripts could not be read ({type(problem).__name__}: {problem})")
        return 0
    print(render_report(tally))
    return 0


if __name__ == "__main__":
    sys.exit(main())
