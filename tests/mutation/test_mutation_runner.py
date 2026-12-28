import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

from codewright_tools.mutation.__main__ import main
from codewright_tools.mutation.execution import MutantResult, Outcome
from codewright_tools.mutation.report import compute_exit_code, render_report
from codewright_tools.mutation.scratch_tree import list_working_tree_paths
from codewright_tools.mutation.session import BaselineFailedError, run_mutation_session
from codewright_tools.mutation.spec import Edit, Mutant, MutationSpec, SpecError, load_spec, parse_spec

CALC_SOURCE = (
    "DELAY = 0\n\n\ndef add(a: int, b: int) -> int:\n    return a + b\n\n\ndef label() -> str:\n    return 'calc'\n"
)
CALC_TEST = (
    "import time\n\nfrom pkg.calc import DELAY, add\n\n\ndef test_add():\n    time.sleep(DELAY)\n    assert add(1, 2) == 3\n"
)
TEST_COMMAND = (sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests")
CALC_FILE = "pkg/calc.py"


def build_mutant(name: str, file: str, old: str, new: str, command: tuple[str, ...] = TEST_COMMAND) -> Mutant:
    return Mutant(name, (Edit(file, old, new),), command)


KILLED_MUTANT: Mutant = build_mutant("kills-add", CALC_FILE, "return a + b", "return a - b")
SURVIVING_MUTANT: Mutant = build_mutant("survives-label", CALC_FILE, "return 'calc'", "return 'other'")


@pytest.fixture
def project(tmp_path: Path) -> Path:
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    (tmp_path / "pkg").mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / CALC_FILE).write_text(CALC_SOURCE, encoding="utf-8")
    (tmp_path / "tests/test_calc.py").write_text(CALC_TEST, encoding="utf-8")
    return tmp_path


def locate_logs(project: Path) -> Path:
    return project.parent / f"{project.name}.logs"


def run_session(project: Path, *mutants: Mutant, timeout_seconds: int = 60, jobs: int = 2) -> list[MutantResult]:
    spec: MutationSpec = MutationSpec(".", timeout_seconds, jobs, tuple(mutants))
    logs: Path = locate_logs(project)
    return run_mutation_session(project, spec, logs)


def outcomes_by_name(results: list[MutantResult]) -> dict[str, Outcome]:
    return {result.mutant.name: result.outcome for result in results}


def test_a_mutant_the_tests_notice_is_killed_and_one_they_miss_survives(project: Path) -> None:
    results: list[MutantResult] = run_session(project, KILLED_MUTANT, SURVIVING_MUTANT)
    assert outcomes_by_name(results) == {"kills-add": Outcome.KILLED, "survives-label": Outcome.SURVIVED}


def test_the_working_tree_is_left_untouched(project: Path) -> None:
    run_session(project, KILLED_MUTANT, SURVIVING_MUTANT)
    assert (project / CALC_FILE).read_text(encoding="utf-8") == CALC_SOURCE


def test_a_mutant_that_cannot_be_applied_is_invalid_and_not_counted_as_killed(project: Path) -> None:
    missing: Mutant = build_mutant("missing", CALC_FILE, "return a * b", "return a")
    ambiguous: Mutant = build_mutant("ambiguous", CALC_FILE, "return", "yield")
    unchanged: Mutant = build_mutant("unchanged", CALC_FILE, "DELAY = 0", "DELAY = 0")
    no_file: Mutant = build_mutant("no-file", "pkg/absent.py", "x", "y")
    results: list[MutantResult] = run_session(project, missing, ambiguous, unchanged, no_file)
    assert set(outcomes_by_name(results).values()) == {Outcome.INVALID}
    assert compute_exit_code(results) == 1


def test_a_mutant_that_hangs_the_tests_times_out_and_counts_as_held(project: Path) -> None:
    hanging: Mutant = build_mutant("hangs", CALC_FILE, "DELAY = 0", "DELAY = 60")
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
        "mutants": [
            {"name": mutant.name, **vars(mutant.edits[0])} for mutant in (KILLED_MUTANT, SURVIVING_MUTANT)
        ],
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
    breaks_pipe: Mutant = build_mutant("pipe", "tests/test_pipe.py", "!= 'c'", "== 'c'")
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


def test_mutants_run_at_the_same_time_in_separate_trees(project: Path) -> None:
    meeting: Path = project.parent / f"{project.name}.meeting"
    meeting.mkdir()
    rendezvous: str = (
        "import pathlib, sys, time\n"
        "from pkg.calc import DELAY\n"
        "if DELAY == 0: sys.exit(0)\n"
        f"meeting = pathlib.Path({str(meeting)!r})\n"
        "(meeting / str(DELAY)).touch()\n"
        "deadline = time.time() + 20\n"
        "while len(list(meeting.iterdir())) < 2 and time.time() < deadline: time.sleep(0.05)\n"
        "sys.exit(1 if len(list(meeting.iterdir())) == 2 else 0)\n"
    )
    command: tuple[str, ...] = (sys.executable, "-c", rendezvous)
    first: Mutant = build_mutant("first", CALC_FILE, "DELAY = 0", "DELAY = 1", command)
    second: Mutant = build_mutant("second", CALC_FILE, "DELAY = 0", "DELAY = 2", command)
    results: list[MutantResult] = run_session(project, first, second)
    assert outcomes_by_name(results) == {"first": Outcome.KILLED, "second": Outcome.KILLED}


def test_a_tree_is_restored_before_its_next_mutant_and_results_keep_the_order_of_the_spec(project: Path) -> None:
    results: list[MutantResult] = run_session(project, KILLED_MUTANT, SURVIVING_MUTANT, KILLED_MUTANT, jobs=1)
    assert [result.outcome for result in results] == [Outcome.KILLED, Outcome.SURVIVED, Outcome.KILLED]


def test_a_mutant_can_run_its_own_command(project: Path) -> None:
    blind: Mutant = build_mutant("blind", CALC_FILE, "return a + b", "return a - b", (sys.executable, "-c", ""))
    results: list[MutantResult] = run_session(project, KILLED_MUTANT, blind)
    assert outcomes_by_name(results) == {"kills-add": Outcome.KILLED, "blind": Outcome.SURVIVED}


def test_the_baseline_of_a_mutants_own_command_must_pass_too(project: Path) -> None:
    broken: Mutant = build_mutant("broken", CALC_FILE, "a + b", "a - b", (sys.executable, "-c", "raise SystemExit(5)"))
    with pytest.raises(BaselineFailedError):
        run_session(project, KILLED_MUTANT, broken)


def test_a_mutant_can_edit_several_places_at_once(project: Path) -> None:
    edits: tuple[Edit, ...] = (
        Edit(CALC_FILE, "return a + b", "return combine(a, b)"),
        Edit(CALC_FILE, "DELAY = 0\n", "DELAY = 0\nfrom pkg.other import combine\n"),
        Edit("pkg/other.py", "a + b", "a * b"),
    )
    (project / "pkg/other.py").write_text("def combine(a, b):\n    return a + b\n", encoding="utf-8")
    spread: Mutant = Mutant("spread", edits, TEST_COMMAND)
    results: list[MutantResult] = run_session(project, spread, SURVIVING_MUTANT, jobs=1)
    assert "assert 2 == 3" in results[0].detail
    assert results[1].outcome is Outcome.SURVIVED


def test_the_full_output_of_a_mutant_is_kept(project: Path) -> None:
    run_session(project, KILLED_MUTANT)
    log: str = (locate_logs(project) / "001-kills-add.log").read_text(encoding="utf-8")
    assert "def test_add" in log


def test_a_mutated_source_is_newer_than_what_was_built_in_the_same_second(project: Path) -> None:
    is_rebuilt: str = (
        "import os, pathlib, sys\n"
        "source, built = pathlib.Path('pkg/calc.py'), pathlib.Path('calc.built')\n"
        "if built.exists() and int(source.stat().st_mtime) <= int(built.stat().st_mtime): sys.exit(0)\n"
        "built.write_text('')\n"
        "sys.exit('a - b' in source.read_text())\n"
    )
    mutant: Mutant = build_mutant("quick", CALC_FILE, "a + b", "a - b", (sys.executable, "-c", is_rebuilt))
    assert run_session(project, mutant)[0].outcome is Outcome.KILLED


def is_running(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    return True


def test_a_timeout_also_stops_what_the_command_started(project: Path) -> None:
    pid_file: Path = project.parent / f"{project.name}.pid"
    script: str = f"grep -q 'DELAY = 0' {CALC_FILE} && exit 0; sleep 60 & echo $! > '{pid_file}'; wait"
    hanging: Mutant = build_mutant("hangs", CALC_FILE, "DELAY = 0", "DELAY = 60", ("sh", "-c", script))
    results: list[MutantResult] = run_session(project, hanging, timeout_seconds=2)
    assert results[0].outcome is Outcome.TIMED_OUT
    pid: int = int(pid_file.read_text())
    deadline: float = time.time() + 5
    while is_running(pid) and time.time() < deadline:
        time.sleep(0.05)
    assert not is_running(pid)


@pytest.mark.parametrize("jobs", [0, -1, "4", True])
def test_a_spec_with_an_impossible_number_of_jobs_is_rejected(jobs: object) -> None:
    with pytest.raises(SpecError, match="jobs"):
        parse_spec({"workdir": ".", "command": ["true"], "jobs": jobs, "mutants": []})


def test_a_mutant_without_any_command_is_rejected() -> None:
    raw_mutant: dict[str, str] = {"name": "m", "file": CALC_FILE, "old": "a", "new": "b"}
    with pytest.raises(SpecError, match="no command"):
        parse_spec({"workdir": ".", "mutants": [raw_mutant]})
