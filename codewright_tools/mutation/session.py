import re
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from queue import SimpleQueue

from codewright_tools.mutation.execution import MutantResult, run_mutant
from codewright_tools.mutation.scratch_tree import ScratchTree, create_scratch_trees
from codewright_tools.mutation.spec import Mutant, MutationSpec
from codewright_tools.mutation.test_run import TestRun, TestRunResult, run_test_command

LOG_SUFFIX = ".log"
UNSAFE_IN_FILE_NAME: re.Pattern[str] = re.compile(r"[^A-Za-z0-9._-]+")
LONGEST_NAME_IN_LOG = 60


class BaselineFailedError(RuntimeError):
    pass


def prepare_log_folder(logs: Path) -> None:
    logs.mkdir(parents=True, exist_ok=True)
    for stale in logs.glob(f"*{LOG_SUFFIX}"):
        stale.unlink()


def name_mutant_log(logs: Path, number: int, mutant: Mutant) -> Path:
    readable: str = UNSAFE_IN_FILE_NAME.sub("-", mutant.name)[:LONGEST_NAME_IN_LOG]
    return logs / f"{number:03}-{readable}{LOG_SUFFIX}"


def check_baseline(tree: ScratchTree, spec: MutationSpec, logs: Path) -> None:
    commands: list[tuple[str, ...]] = list(dict.fromkeys(mutant.command for mutant in spec.mutants))
    for number, command in enumerate(commands, start=1):
        log: Path = logs / f"baseline-{tree.root.parent.name}-{number}{LOG_SUFFIX}"
        baseline: TestRunResult = run_test_command(tree, spec.workdir, command, spec.timeout_seconds, log)
        if baseline.run is not TestRun.PASSED:
            raise BaselineFailedError(
                f"the unmutated copy does not pass ({baseline.run.value}): {' '.join(command)} in {spec.workdir}\n"
                f"output: {log}\n"
                f"{spec.jobs} jobs were allowed at once: if the command passes alone, set \"jobs\" to 1"
            )


def run_mutation_session(repo: Path, spec: MutationSpec, logs: Path) -> list[MutantResult]:
    """Each tree runs its own baseline: a build may record the absolute path of the tree it ran in,
    and trees that pass side by side show that the tests can run in parallel."""
    prepare_log_folder(logs)
    if not spec.mutants:
        return []
    workers: int = min(spec.jobs, len(spec.mutants))
    with tempfile.TemporaryDirectory(prefix="mutation-") as temporary:
        trees: list[ScratchTree] = create_scratch_trees(repo, Path(temporary), workers)
        idle_trees: SimpleQueue[ScratchTree] = SimpleQueue()
        for tree in trees:
            idle_trees.put(tree)

        def run_in_idle_tree(number: int, mutant: Mutant) -> MutantResult:
            tree: ScratchTree = idle_trees.get()
            try:
                log: Path = name_mutant_log(logs, number, mutant)
                return run_mutant(tree, spec, mutant, log)
            finally:
                idle_trees.put(tree)

        with ThreadPoolExecutor(workers) as pool:
            list(pool.map(lambda tree: check_baseline(tree, spec, logs), trees))
            return list(pool.map(run_in_idle_tree, range(1, len(spec.mutants) + 1), spec.mutants))
