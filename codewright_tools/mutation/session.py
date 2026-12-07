import tempfile
from pathlib import Path

from codewright_tools.mutation.execution import MutantResult, TestRun, TestRunResult, run_mutant, run_test_command
from codewright_tools.mutation.scratch_tree import copy_working_tree
from codewright_tools.mutation.spec import MutationSpec

SCRATCH_FOLDER = "tree"


class BaselineFailedError(RuntimeError):
    pass


def run_mutation_session(repo: Path, spec: MutationSpec) -> list[MutantResult]:
    with tempfile.TemporaryDirectory(prefix="mutation-") as temporary:
        scratch: Path = Path(temporary) / SCRATCH_FOLDER
        copy_working_tree(repo, scratch)
        baseline: TestRunResult = run_test_command(scratch, spec)
        if baseline.run is not TestRun.PASSED:
            raise BaselineFailedError(
                f"the unmutated copy does not pass ({baseline.run.value}): {' '.join(spec.command)} in {spec.workdir}"
            )
        return [run_mutant(scratch, spec, mutant) for mutant in spec.mutants]
