import argparse
import subprocess
import sys
from pathlib import Path

from codewright_tools.mutation.execution import MutantResult
from codewright_tools.mutation.report import compute_exit_code, render_report
from codewright_tools.mutation.session import BaselineFailedError, run_mutation_session
from codewright_tools.mutation.spec import MutationSpec, SpecError, load_spec

USAGE_ERROR_EXIT_CODE = 2
LOG_FOLDER_SUFFIX = ".logs"


def parse_arguments(argv: list[str] | None) -> argparse.Namespace:
    parser: argparse.ArgumentParser = argparse.ArgumentParser(
        prog="codewright-mutate",
        description="Apply each mutant of a spec to scratch copies of the working tree, several at once, and report which ones the tests kill.",
    )
    parser.add_argument("spec", type=Path, help="JSON file: workdir, command, timeout_seconds, jobs, mutants")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    arguments: argparse.Namespace = parse_arguments(argv)
    logs: Path = arguments.spec.resolve().with_suffix(LOG_FOLDER_SUFFIX)
    try:
        spec: MutationSpec = load_spec(arguments.spec)
        results: list[MutantResult] = run_mutation_session(Path.cwd(), spec, logs)
    except (SpecError, BaselineFailedError, OSError) as error:
        print(error, file=sys.stderr)
        return USAGE_ERROR_EXIT_CODE
    except subprocess.CalledProcessError as error:
        print(error.stderr, file=sys.stderr)
        return USAGE_ERROR_EXIT_CODE
    print(render_report(results))
    print(f"full output of each run: {logs}")
    return compute_exit_code(results)


if __name__ == "__main__":
    sys.exit(main())
