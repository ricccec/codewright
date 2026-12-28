from collections import Counter

from codewright_tools.mutation.execution import MutantResult, Outcome
from codewright_tools.mutation.spec import Mutant

TABLE_HEADER = "| mutant | file | outcome | detail |\n|---|---|---|---|"
FAILING_EXIT_CODE = 1
HOLDING_OUTCOMES: frozenset[Outcome] = frozenset({Outcome.KILLED, Outcome.TIMED_OUT})


def format_row(result: MutantResult) -> str:
    mutant: Mutant = result.mutant
    files: str = ", ".join(dict.fromkeys(edit.file for edit in mutant.edits))
    return f"| {mutant.name} | {files} | {result.outcome.value} | {result.detail} |"


def format_summary(results: list[MutantResult]) -> str:
    counts: Counter[Outcome] = Counter(result.outcome for result in results)
    held: int = sum(counts[outcome] for outcome in HOLDING_OUTCOMES)
    return (
        f"{len(results)} mutants: {held} held ({counts[Outcome.KILLED]} killed, {counts[Outcome.TIMED_OUT]} timed out), "
        f"{counts[Outcome.SURVIVED]} survived, {counts[Outcome.INVALID]} invalid"
    )


def render_report(results: list[MutantResult]) -> str:
    rows: list[str] = [format_row(result) for result in results]
    return "\n".join([TABLE_HEADER, *rows, "", format_summary(results)])


def compute_exit_code(results: list[MutantResult]) -> int:
    return 0 if all(result.outcome in HOLDING_OUTCOMES for result in results) else FAILING_EXIT_CODE
