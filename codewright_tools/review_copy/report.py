from codewright_tools.review_copy.execution import CommandRun, ReviewRuns
from codewright_tools.review_copy.request import CopyRequest

PASSED_TAIL_LINES = 10
FAILED_TAIL_LINES = 40
FAIL_MARK = "FAIL"
FAILING_EXIT_CODE = 1


def read_log_lines(run: CommandRun) -> list[str]:
    return run.log.read_text(encoding="utf-8", errors="replace").splitlines()


def select_log_tail(run: CommandRun) -> list[str]:
    kept: int = PASSED_TAIL_LINES if run.exit_code == 0 else FAILED_TAIL_LINES
    return read_log_lines(run)[-kept:]


def select_checker_lines(run: CommandRun) -> list[str]:
    failures: list[str] = [line for line in read_log_lines(run) if FAIL_MARK in line]
    if failures or run.exit_code == 0:
        return failures
    return select_log_tail(run)


def format_run(title: str, run: CommandRun, lines: list[str]) -> str:
    heading: str = f"## {title}: exit {run.exit_code}\n`{run.command}`\nlog: {run.log}"
    return "\n".join([heading, *lines])


def format_unnamed_changes(unnamed: list[str]) -> str:
    if not unnamed:
        return "## Changed in the working tree but not named: none"
    return "\n".join(["## Changed in the working tree but not named, so not in the copy", *[f"- {path}" for path in unnamed]])


def render_report(request: CopyRequest, runs: ReviewRuns, unnamed: list[str]) -> str:
    summary: str = f"Review copy: {request.scratch} ({len(request.copied)} copied, {len(request.deleted)} deleted)"
    suites: list[str] = [
        format_run(f"Suite {number}", run, select_log_tail(run)) for number, run in enumerate(runs.suites, start=1)
    ]
    checker: str = format_run("Checker, on the working tree", runs.checker, select_checker_lines(runs.checker))
    return "\n\n".join([summary, *suites, checker, format_unnamed_changes(unnamed)])


def compute_exit_code(runs: ReviewRuns) -> int:
    return 0 if all(run.exit_code == 0 for run in (*runs.suites, runs.checker)) else FAILING_EXIT_CODE
