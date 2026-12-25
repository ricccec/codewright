from codewright_tools.review_copy.report import format_run, select_checker_lines, select_log_tail
from codewright_tools.streams.landing import Landing
from codewright_tools.streams.registry import Stream
from codewright_tools.streams.trial import SuitesRun, Trial


def format_stream(stream: Stream) -> str:
    touches: str = ", ".join(stream.touches)
    return "\n".join(
        [
            f"milestone {stream.milestone}: {stream.worktree}",
            f"  branch {stream.branch}, lands on {stream.target_branch}",
            f"  touches {touches}",
        ]
    )


def format_outside_paths(stream: Stream, outside: list[str]) -> str:
    if not outside:
        return f"{stream.name}: every changed file is inside what the stream touches"
    heading: str = f"{stream.name}: changed outside what the stream touches ({', '.join(stream.touches)})"
    return "\n".join([heading, *[f"- {path}" for path in outside]])


def format_landing(stream: Stream, landing: Landing) -> str:
    verdict: str = f"landed on {stream.target_branch}" if landing.landed else "NOT landed: a run failed after the rebase"
    summary: str = f"{stream.name}: {verdict}\ncommits: {landing.commit_range}"
    if landing.runs is None:
        return f"{summary}\n{stream.target_branch} had not moved, so nothing was rebased and no suite ran again"
    suites: list[str] = [
        format_run(f"Suite {number}", run, select_log_tail(run)) for number, run in enumerate(landing.runs.suites, start=1)
    ]
    checker: str = format_run("Checker", landing.runs.checker, select_checker_lines(landing.runs.checker))
    return "\n\n".join([summary, *suites, checker])


def format_suites_run(run: SuitesRun) -> str:
    suites: list[str] = [
        format_run(f"{run.label}, suite {number}", suite, select_log_tail(suite)) for number, suite in enumerate(run.suites, start=1)
    ]
    return "\n\n".join([f"# {run.label}: {run.seconds:.0f}s", *suites])


def format_isolation(trial: Trial) -> str:
    if trial.broken.passed:
        return "NOT ISOLATED: the suites passed with the file broken, so they do not test the worktree's own code"
    return "isolated: the suites failed with the file broken, as they should"


def format_trial(trial: Trial) -> str:
    runs: list[str] = [format_suites_run(run) for run in (trial.alone, *trial.together, trial.broken)]
    summary: str = f"two at once took {trial.slowdown:.1f} times as long as one alone\n{format_isolation(trial)}"
    return "\n\n".join([summary, *runs])
