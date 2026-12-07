import json
import subprocess
import sys
from pathlib import Path

import pytest

from codewright_tools.mutation.__main__ import main
from codewright_tools.mutation.execution import MutantResult, Outcome
from codewright_tools.mutation.report import compute_exit_code, render_report
from codewright_tools.mutation.scratch_tree import list_working_tree_paths
from codewright_tools.mutation.session import BaselineFailedError, run_mutation_session
from codewright_tools.mutation.spec import Mutant, MutationSpec, SpecError, load_spec

CALC_SOURCE = (
    "DELAY = 0\n\n\ndef add(a: int, b: int) -> int:\n    return a + b\n\n\ndef label() -> str:\n    return 'calc'\n"
)
CALC_TEST = (
    "import time\n\nfrom pkg.calc import DELAY, add\n\n\ndef test_add():\n    time.sleep(DELAY)\n    assert add(1, 2) == 3\n"
)
TEST_COMMAND = (sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests")
CALC_FILE = "pkg/calc.py"
KILLED_MUTANT: Mutant = Mutant("kills-add", CALC_FILE, "return a + b", "return a - b")
SURVIVING_MUTANT: Mutant = Mutant("survives-label", CALC_FILE, "return 'calc'", "return 'other'")


@pytest.fixture
def project(tmp_path: Path) -> Path:
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / "pkg").mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / CALC_FILE).write_text(CALC_SOURCE, encoding="utf-8")
    (tmp_path / "tests/test_calc.py").write_text(CALC_TEST, encoding="utf-8")
    return tmp_path


def build_spec(*mutants: Mutant, timeout_seconds: int = 60) -> MutationSpec:
    return MutationSpec(".", TEST_COMMAND, timeout_seconds, tuple(mutants))


def run_session(project: Path, *mutants: Mutant, timeout_seconds: int = 60) -> list[MutantResult]:
    spec: MutationSpec = build_spec(*mutants, timeout_seconds=timeout_seconds)
    return run_mutation_session(project, spec)


def outcomes_by_name(results: list[MutantResult]) -> dict[str, Outcome]:
    return {result.mutant.name: result.outcome for result in results}


def test_a_mutant_the_tests_notice_is_killed_and_one_they_miss_survives(project: Path) -> None:
    results: list[MutantResult] = run_session(project, KILLED_MUTANT, SURVIVING_MUTANT)
    assert outcomes_by_name(results) == {"kills-add": Outcome.KILLED, "survives-label": Outcome.SURVIVED}


def test_the_working_tree_is_left_untouched(project: Path) -> None:
    run_session(project, KILLED_MUTANT, SURVIVING_MUTANT)
    assert (project / CALC_FILE).read_text(encoding="utf-8") == CALC_SOURCE


def test_a_mutant_that_cannot_be_applied_is_invalid_and_not_counted_as_killed(project: Path) -> None:
    missing: Mutant = Mutant("missing", CALC_FILE, "return a * b", "return a")
    ambiguous: Mutant = Mutant("ambiguous", CALC_FILE, "return", "yield")
    unchanged: Mutant = Mutant("unchanged", CALC_FILE, "DELAY = 0", "DELAY = 0")
    no_file: Mutant = Mutant("no-file", "pkg/absent.py", "x", "y")
    results: list[MutantResult] = run_session(project, missing, ambiguous, unchanged, no_file)
    assert set(outcomes_by_name(results).values()) == {Outcome.INVALID}
    assert compute_exit_code(results) == 1


def test_a_mutant_that_hangs_the_tests_times_out_and_counts_as_held(project: Path) -> None:
    hanging: Mutant = Mutant("hangs", CALC_FILE, "DELAY = 0", "DELAY = 60")
    results: list[MutantResult] = run_session(project, hanging, timeout_seconds=5)
    assert outcomes_by_name(results) == {"hangs": Outcome.TIMED_OUT}
    assert compute_exit_code(results) == 0


def test_a_failing_baseline_stops_the_session_before_any_mutant(project: Path) -> None:
    (project / "tests/test_calc.py").write_text("def test_red():\n    assert False\n", encoding="utf-8")
    with pytest.raises(BaselineFailedError):
        run_session(project, KILLED_MUTANT)


def test_bytecode_is_not_copied_into_the_scratch_tree(project: Path) -> None:
    (project / "pkg/calc.cpython-312.pyc").write_bytes(b"stale")
    assert "pkg/calc.cpython-312.pyc" not in list_working_tree_paths(project)
    assert CALC_FILE in list_working_tree_paths(project)


def test_the_report_counts_held_and_surviving_mutants(project: Path) -> None:
    results: list[MutantResult] = run_session(project, KILLED_MUTANT, SURVIVING_MUTANT)
    report: str = render_report(results)
    assert "2 mutants: 1 held (1 killed, 0 timed out), 1 survived, 0 invalid" in report
    assert compute_exit_code(results) == 1


def test_the_command_line_prints_the_report_and_fails_on_a_survivor(
    project: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    spec_file: Path = project / "spec.json"
    raw: dict = {
        "workdir": ".",
        "command": list(TEST_COMMAND),
        "mutants": [vars(KILLED_MUTANT), vars(SURVIVING_MUTANT)],
    }
    serialized_spec: str = json.dumps(raw)
    spec_file.write_text(serialized_spec, encoding="utf-8")
    monkeypatch.chdir(project)
    exit_code: int = main([str(spec_file)])
    assert exit_code == 1
    assert "| survives-label | pkg/calc.py | survived |" in capsys.readouterr().out


def test_a_spec_without_mutants_is_rejected(tmp_path: Path) -> None:
    spec_file: Path = tmp_path / "spec.json"
    serialized_spec: str = json.dumps({"workdir": ".", "command": ["true"]})
    spec_file.write_text(serialized_spec, encoding="utf-8")
    with pytest.raises(SpecError):
        load_spec(spec_file)


def test_a_killed_mutant_reports_the_failure_that_killed_it(project: Path) -> None:
    results: list[MutantResult] = run_session(project, KILLED_MUTANT)
    killed: MutantResult = results[0]
    assert killed.outcome is Outcome.KILLED
    assert "assert -1 == 3" in killed.detail


def test_a_failure_detail_cannot_break_the_report_table(project: Path) -> None:
    piped_test: str = "def test_pipe():\n    assert 'a|b' != 'c'\n"
    (project / "tests/test_pipe.py").write_text(piped_test, encoding="utf-8")
    breaks_pipe: Mutant = Mutant("pipe", "tests/test_pipe.py", "!= 'c'", "== 'c'")
    results: list[MutantResult] = run_session(project, breaks_pipe)
    report: str = render_report(results)
    row: str = next(line for line in report.splitlines() if line.startswith("| pipe "))
    assert row.count(" | ") == 3


def test_an_absolute_workdir_is_refused_because_it_would_escape_the_scratch_copy(tmp_path: Path) -> None:
    spec_path: Path = tmp_path / "spec.json"
    raw_spec: dict[str, object] = {"workdir": str(tmp_path), "command": ["true"], "mutants": []}
    spec_text: str = json.dumps(raw_spec)
    spec_path.write_text(spec_text, encoding="utf-8")
    with pytest.raises(SpecError, match="relative"):
        load_spec(spec_path)
