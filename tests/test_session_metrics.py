import itertools
import json
import subprocess
import sys
from pathlib import Path

import pytest

METRICS_SCRIPT: Path = Path(__file__).parent.parent / "dev" / "session_metrics.py"
SESSION_ID: str = "session-1"
COPIED_SESSION_ID: str = "session-2"
_id_numbers = itertools.count(1)


def _assistant(timestamp: str, text: str, tool_names: list[str], model: str, stop_reason: str = "tool_use") -> dict:
    content: list[dict] = [{"type": "text", "text": text}, *({"type": "tool_use", "name": name, "input": {}} for name in tool_names)]
    usage: dict[str, int] = {"output_tokens": 1000, "input_tokens": 10, "cache_creation_input_tokens": 90, "cache_read_input_tokens": 5000}
    message: dict = {"id": f"msg_{next(_id_numbers)}", "model": model, "content": content, "usage": usage, "stop_reason": stop_reason}
    return {"type": "assistant", "uuid": f"entry-{next(_id_numbers)}", "timestamp": timestamp, "message": message}


def _user(timestamp: str, text: str) -> dict:
    return {"type": "user", "uuid": f"entry-{next(_id_numbers)}", "timestamp": timestamp, "message": {"role": "user", "content": text}}


def _write_jsonl(path: Path, entries: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(entry) + "\n" for entry in entries))


def _build_projects_root(root: Path) -> None:
    project: Path = root / "-Users-me-code-app"
    lead_entries: list[dict] = [
        {"type": "system", "agentSetting": "codewright:arch", "timestamp": "2026-12-20T10:00:00Z"},
        _assistant("2026-12-20T10:01:00Z", "Shall I start milestone 2?", [], "claude-opus-5-5", stop_reason="end_turn"),
    ]
    _write_jsonl(project / f"{SESSION_ID}.jsonl", lead_entries)
    subagents: Path = project / SESSION_ID / "subagents"
    subagents.mkdir(parents=True)
    (subagents / "agent-g.meta.json").write_text(json.dumps({"agentType": "codewright:groundworker"}))
    groundworker_entries: list[dict] = [
        _user("2026-12-20T10:02:00Z", "PREPARE milestone 2 change 1"),
        _assistant("2026-12-20T10:04:00Z", "", ["Read", "Edit", "Bash"], "claude-sonnet-5-5"),
        _user("2026-12-20T10:05:00Z", "FIX prepare 1 round 1. One finding."),
        _assistant("2026-12-20T13:05:00Z", "NOTHING TO PREPARE 1: the plan's seam exists.", [], "claude-sonnet-5-5", stop_reason="end_turn"),
    ]
    _write_jsonl(subagents / "agent-g.jsonl", groundworker_entries)
    (subagents / "agent-x.meta.json").write_text(json.dumps({"agentType": "general-purpose"}))
    _write_jsonl(subagents / "agent-x.jsonl", [_assistant("2026-12-20T10:03:00Z", "", ["Read"], "claude-opus-5-5")])


def _write_coder(root: Path, session_id: str, entries: list[dict]) -> None:
    subagents: Path = root / "-Users-me-code-app" / session_id / "subagents"
    _write_jsonl(subagents / "agent-c.jsonl", entries)
    (subagents / "agent-c.meta.json").write_text(json.dumps({"agentType": "codewright:coder"}))


def _run_metrics(root: Path, *extra_arguments: str) -> list[str]:
    completed = subprocess.run([sys.executable, str(METRICS_SCRIPT), "--root", str(root), *extra_arguments], capture_output=True, text=True, check=True)
    return completed.stdout.splitlines()


def _row_of(lines: list[str], role: str) -> list[str]:
    return next(line for line in lines if line.startswith(role)).removeprefix(role).split()


def test_groundworker_row_counts_tools_edits_fix_rounds_and_nothing_to_prepare(tmp_path: Path):
    _build_projects_root(tmp_path)
    spawns, active_minutes, tools, edits, output_k, fresh_k, fixes, nothing_to_prepare, asks = _row_of(_run_metrics(tmp_path), "groundworker")
    assert (spawns, tools, edits, output_k, fixes, nothing_to_prepare, asks) == ("1", "3", "1.0", "2.0", "1", "1", "0")
    assert active_minutes == "3", "the three-hour gap before the last message is idle time"


def test_lead_row_counts_a_turn_that_ends_on_a_question(tmp_path: Path):
    _build_projects_root(tmp_path)
    assert _row_of(_run_metrics(tmp_path), "arch (lead)")[-1] == "1"


def test_agents_outside_the_plugin_are_left_out(tmp_path: Path):
    _build_projects_root(tmp_path)
    lines: list[str] = _run_metrics(tmp_path)
    assert not any(line.startswith("general-purpose") for line in lines)
    assert lines[-1] == "output tokens by model family: sonnet 67%, opus 33%"


def test_since_leaves_out_transcripts_started_earlier(tmp_path: Path):
    _build_projects_root(tmp_path)
    lines: list[str] = _run_metrics(tmp_path, "--since", "2026-12-21")
    assert not any(line.startswith(("groundworker", "arch")) for line in lines)


def test_response_split_over_entries_counts_its_usage_once_and_all_its_tool_calls(tmp_path: Path):
    parts: list[dict] = [_assistant("2026-12-20T10:00:00Z", "", [tool], "claude-sonnet-5-5") for tool in ("Read", "Edit", "Bash")]
    for part in parts:
        part["message"]["id"] = "msg_split"
    _write_coder(tmp_path, SESSION_ID, parts)
    spawns, _, tools, edits, output_k, *_ = _row_of(_run_metrics(tmp_path), "coder")
    assert (spawns, tools, edits, output_k) == ("1", "3", "1.0", "1.0")


def test_same_subagent_under_two_sessions_counts_once(tmp_path: Path):
    entries: list[dict] = [_user("2026-12-20T10:00:00Z", "FIX build 1 round 1."), _assistant("2026-12-20T10:01:00Z", "", ["Edit"], "claude-sonnet-5-5")]
    bookkeeping: list[dict] = [{"type": "api-request", "timestamp": f"2026-12-20T10:0{minute}:00Z"} for minute in (0, 1)]
    _write_coder(tmp_path, SESSION_ID, [*entries, *bookkeeping])
    _write_coder(tmp_path, COPIED_SESSION_ID, [*entries, *bookkeeping])
    spawns, active_minutes, tools, _, output_k, _, fixes, *_ = _row_of(_run_metrics(tmp_path), "coder")
    assert (spawns, active_minutes, tools, output_k, fixes) == ("1", "1", "1", "1.0", "1")


def test_session_closed_before_any_response_is_no_spawn(tmp_path: Path):
    _write_coder(tmp_path, SESSION_ID, [_user("2026-12-20T10:00:00Z", "BUILD milestone 1 change 1")])
    assert _row_of(_run_metrics(tmp_path), "coder")[0] == "0"


@pytest.mark.parametrize("continued_session_id", [SESSION_ID, COPIED_SESSION_ID])
def test_copied_session_that_went_on_adds_its_new_work_to_the_same_spawn(tmp_path: Path, continued_session_id: str):
    shared: list[dict] = [_assistant("2026-12-20T10:00:00Z", "", ["Read"], "claude-sonnet-5-5")]
    continued: list[dict] = [*shared, _assistant("2026-12-20T10:01:00Z", "", ["Edit"], "claude-sonnet-5-5")]
    for session_id in (SESSION_ID, COPIED_SESSION_ID):
        _write_coder(tmp_path, session_id, continued if session_id == continued_session_id else shared)
    spawns, _, tools, _, output_k, *_ = _row_of(_run_metrics(tmp_path), "coder")
    assert (spawns, tools, output_k) == ("1", "2", "2.0")
