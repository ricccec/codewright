import itertools
import json
import re
from pathlib import Path

import pytest

from codewright_tools.timing.__main__ import main
from codewright_tools.timing.activity import Activity, classify_command, compile_suites_pattern

SESSION_ID = "session-1"
_numbers = itertools.count(1)


def _call(minute: float, command: str, call_id: str) -> dict:
    block: dict = {"type": "tool_use", "id": call_id, "name": "Bash", "input": {"command": command}}
    return _entry("assistant", minute, [block])


def _result(minute: float, call_id: str, output: str = "done") -> dict:
    return _entry("user", minute, [{"type": "tool_result", "tool_use_id": call_id, "content": output}])


def _entry(entry_type: str, minute: float, content: list[dict]) -> dict:
    seconds: int = round(minute * 60)
    timestamp: str = f"2026-12-20T{10 + seconds // 3600}:{seconds // 60 % 60:02}:{seconds % 60:02}Z"
    return {"type": entry_type, "uuid": f"e{next(_numbers)}", "timestamp": timestamp, "message": {"content": content}}


def _write_jsonl(path: Path, entries: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(entry) + "\n" for entry in entries), encoding="utf-8")


@pytest.fixture
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    config: Path = tmp_path / "app/.claude/codewright.json"
    config.parent.mkdir(parents=True)
    config.write_text(json.dumps({"suites": "make test"}), encoding="utf-8")
    monkeypatch.chdir(tmp_path / "app")
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "claude"))
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", SESSION_ID)
    folder: Path = tmp_path / "claude/projects/-app"
    _write_jsonl(folder / f"{SESSION_ID}.jsonl", [_entry("user", 0, []), _entry("assistant", 1, [])])
    return folder / SESSION_ID / "subagents"


def _write_role(subagents: Path, agent_type: str, entries: list[dict]) -> None:
    _write_jsonl(subagents / f"agent-{agent_type[-3:]}.jsonl", entries)
    (subagents / f"agent-{agent_type[-3:]}.meta.json").write_text(json.dumps({"agentType": agent_type}))


def _run_timing(capsys: pytest.CaptureFixture[str], *arguments: str) -> list[str]:
    assert main(list(arguments)) == 0
    return capsys.readouterr().out.splitlines()


def _cells(lines: list[str], role: str) -> list[str]:
    row: str = next(line for line in lines if line.startswith(f"| {role} |"))
    return [cell.strip() for cell in row.strip("|").split("|")][1:]


def test_time_is_split_between_the_model_and_kinds_of_command(project: Path, capsys: pytest.CaptureFixture[str]) -> None:
    entries: list[dict] = [_entry("user", 0, []), _call(2, "make test 2>&1", "a"), _result(8, "a")]
    _write_role(project, "codewright:coder", [*entries, _call(8, "codewright-check", "b"), _result(10, "b")])
    lines: list[str] = _run_timing(capsys)
    assert _cells(lines, "coder") == ["10", "20%", "60%", "0%", "0%", "20%", "0%", "0%"]


def test_a_waiting_loop_counts_as_the_command_it_waits_for(project: Path, capsys: pytest.CaptureFixture[str]) -> None:
    moved: str = "Command was moved to the background (ID: b1)"
    entries: list[dict] = [_call(0, "make test", "a"), _result(3, "a", moved), _call(3, "git status", "b"), _result(3, "b")]
    loop: list[dict] = [_call(3, "for _ in 1 2; do sleep 5; done", "c"), _result(6, "c")]
    _write_role(project, "codewright:coder", [*entries, *loop])
    lines: list[str] = _run_timing(capsys)
    assert _cells(lines, "coder")[2] == "100%"


def test_a_kind_of_command_that_takes_most_of_the_time_stands_out(project: Path, capsys: pytest.CaptureFixture[str]) -> None:
    calls: list[list[dict]] = [[_call(m, "codewright-mutate s.json", f"c{m}"), _result(m + 9, f"c{m}")] for m in (0, 9, 18, 27)]
    _write_role(project, "codewright:test-writer", list(itertools.chain(*calls)))
    assert _run_timing(capsys)[-1] == "STANDS OUT: mutation took 97% of the time, 36 minutes"


def test_a_short_session_is_not_judged(project: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _write_role(project, "codewright:coder", [_call(0, "make test", "a"), _result(9, "a")])
    assert _run_timing(capsys)[-1].startswith("NOTHING STANDS OUT")


def test_since_leaves_out_what_came_before(project: Path, capsys: pytest.CaptureFixture[str]) -> None:
    entries: list[dict] = [_call(0, "make test", "a"), _result(9, "a"), _call(9, "git diff", "b"), _result(14, "b")]
    _write_role(project, "codewright:coder", entries)
    lines: list[str] = _run_timing(capsys, "--since", "2026-12-20T10:10:00Z")
    assert _cells(lines, "coder")[0] == "5"


def test_agents_outside_the_plugin_are_left_out(project: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _write_role(project, "general-purpose", [_call(0, "make test", "a"), _result(9, "a")])
    assert not any("general-purpose" in line for line in _run_timing(capsys))


def test_an_unknown_session_reports_no_timing_instead_of_failing(project: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert _run_timing(capsys, "--session", "absent")[0].startswith("NO TIMING")


def test_a_transcript_in_an_unknown_format_reports_no_timing(project: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _write_role(project, "codewright:coder", [{"type": "user", "uuid": "x", "timestamp": "2026-12-20T10:00:00Z"}])
    assert _run_timing(capsys)[0].startswith("NO TIMING")


@pytest.mark.parametrize(
    ("command", "activity"),
    [
        ("cd app && make test 2>&1 | tail", Activity.SUITES),
        ("{ make test; echo done; } > log", Activity.SUITES),
        ("make test TESTARGS=-sf=map*", Activity.SOME_TESTS),
        (".venv/bin/python -m pytest tests/test_a.py", Activity.SOME_TESTS),
        ("$PY tests/test_tabs.py", Activity.SOME_TESTS),
        ("codewright-review-copy /tmp/x --copy a", Activity.SUITES),
        ("python3 mutate.py", Activity.MUTATION),
        ("make debug", Activity.CHECKS),
        ("while true; do sleep 5; done", Activity.WAITING),
        ("git status", Activity.OTHER),
    ],
)
def test_a_command_is_classified_by_what_it_runs(command: str, activity: Activity) -> None:
    suites: re.Pattern[str] | None = compile_suites_pattern("CI=1 make test")
    assert classify_command(command, suites) is activity
