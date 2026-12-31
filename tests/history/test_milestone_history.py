import itertools
import json
import os
import subprocess
from pathlib import Path

import pytest

from codewright_tools.history.__main__ import main

SESSION_ID = "session-1"
SINCE = "2026-12-20T10:00:00Z"
FACTS: dict = {"title": "Import contacts", "profile": "feature", "commits": {}, "findings": {"bug": 1}, "notes": []}
_numbers = itertools.count(1)


def _entry(entry_type: str, minute: int, content: str | list[dict], **message: object) -> dict:
    timestamp: str = f"2026-12-20T{10 + minute // 60}:{minute % 60:02}:00Z"
    number: int = next(_numbers)
    return {"type": entry_type, "uuid": f"e{number}", "timestamp": timestamp, "message": {"id": f"m{number}", "content": content, **message}}


def _hand_back(minute: int, report: str) -> dict:
    block: dict = {"type": "tool_use", "id": f"h{minute}", "name": "SubagentHandback", "input": {"text": f"READY build 1 round 1 {report}"}}
    return _entry("assistant", minute, [block], model="claude-sonnet-5-6", usage={"output_tokens": 100, "input_tokens": 7})


def _write_jsonl(path: Path, entries: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(entry) + "\n" for entry in entries), encoding="utf-8")


def _write_role(session: Path, agent: str, role: str, entries: list[dict]) -> None:
    _write_jsonl(session / f"subagents/agent-{agent}.jsonl", entries)
    (session / f"subagents/agent-{agent}.meta.json").write_text(json.dumps({"agentType": f"codewright:{role}"}))


@pytest.fixture
def project(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    for role in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{role}_NAME", "Reviewer")
        monkeypatch.setenv(f"GIT_{role}_EMAIL", "reviewer@example.invalid")
    checkout: Path = tmp_path / "app"
    (checkout / ".claude").mkdir(parents=True)
    paths: dict = {"status": "docs/codewright/status.md", "refactor_plan": "docs/codewright/plan.md"}
    (checkout / ".claude/codewright.json").write_text(json.dumps({"paths": paths, "suites": "make test"}))
    _git(checkout, "init", "-q")
    monkeypatch.chdir(checkout)
    monkeypatch.setenv("CLAUDE_CONFIG_DIR", str(tmp_path / "claude"))
    monkeypatch.setenv("CLAUDE_CODE_SESSION_ID", SESSION_ID)
    return checkout


@pytest.fixture
def session(project: Path, tmp_path: Path) -> Path:
    folder: Path = tmp_path / "claude/projects/-app"
    _write_jsonl(folder / f"{SESSION_ID}.jsonl", [_entry("user", 0, "go"), _entry("assistant", 2, [])])
    return folder / SESSION_ID


@pytest.fixture
def other_session(session: Path) -> Path:
    return session.with_name("session-2")


def _git(repo: Path, *arguments: str) -> str:
    return subprocess.run(["git", *arguments], cwd=repo, capture_output=True, text=True, check=True).stdout.strip()


def _commit(repo: Path, files: dict[str, str]) -> str:
    for name, content in files.items():
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_text(content)
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "change")
    return _git(repo, "rev-parse", "HEAD")


def _add(milestone: str, **facts: object) -> int:
    facts_path: Path = Path("../facts.json")
    facts_path.write_text(json.dumps({**FACTS, **facts}))
    return main(["add", milestone, "--since", SINCE, "--facts", str(facts_path)])


def _read_history(project: Path) -> list[dict]:
    return [json.loads(line) for line in (project / "docs/codewright/history.jsonl").read_text().splitlines()]


def test_a_milestone_is_recorded_with_the_work_of_its_own_roles(project: Path, session: Path) -> None:
    fix: dict = _entry("user", 6, "FIX build 1 round 2. Review: x.md")
    _write_role(session, "a", "coder", [_entry("user", 0, "plan"), _hand_back(5, "milestone-04b-build-report.md"), fix])
    _write_role(session, "b", "coder", [_entry("user", 0, "plan"), _hand_back(9, "milestone-05-build-report.md")])
    assert _add("4b") == 0
    [record] = _read_history(project)
    assert (record["milestone"], record["title"], record["findings"]) == ("4b", "Import contacts", {"bug": 1})
    tokens: dict = {"sonnet": {"output": 100, "input": 7, "cached": 0}}
    assert record["roles"] == {"coder": {"spawns": 1, "minutes": {"model": 5}, "tokens": tokens}}
    assert record["fix_rounds"] == {"build": 1}
    assert record["lead"]["shared_with"] == ["5"]


def test_the_work_of_every_session_of_the_project_counts(project: Path, session: Path, other_session: Path) -> None:
    _write_jsonl(other_session.with_suffix(".jsonl"), [_entry("user", 20, "go"), _entry("assistant", 23, [])])
    _write_role(other_session, "c", "coder", [_entry("user", 20, "x"), _hand_back(24, "milestone-04-build-report.md")])
    _add("4")
    [record] = _read_history(project)
    assert record["lead"]["sessions"] == 2
    assert record["lead"]["minutes"] == {"model": 5}
    assert record["roles"]["coder"]["spawns"] == 1


def test_a_copied_session_is_counted_once(project: Path, session: Path, other_session: Path) -> None:
    entries: list[dict] = [_entry("user", 0, "x"), _hand_back(4, "milestone-04-build-report.md")]
    _write_role(session, "a", "coder", entries)
    _write_jsonl(other_session.with_suffix(".jsonl"), [_entry("user", 1, "go")])
    _write_role(other_session, "a", "coder", entries)
    _add("4")
    [record] = _read_history(project)
    assert record["roles"]["coder"]["minutes"] == {"model": 4}
    assert record["roles"]["coder"]["spawns"] == 1


def test_the_lines_of_code_and_tests_are_counted_apart(project: Path, session: Path) -> None:
    _commit(project, {"src/old.py": "a\nb\nc\nd\n"})
    (project / "src/new.py").write_text((project / "src/old.py").read_text() + "e\n")
    (project / "src/old.py").unlink()
    first: str = _commit(project, {"tests/test_new.py": "x\ny\n", "docs/codewright/status.md": "s\n", "README.md": "r\n"})
    second: str = _commit(project, {"web/list.spec.ts": "z\n"})
    _add("4", commits={".": [first, f"{first}..{second}"]})
    [record] = _read_history(project)
    assert record["commits"] == 2
    assert record["lines"] == {"code": {"added": 1, "removed": 0}, "tests": {"added": 3, "removed": 0}}


@pytest.mark.parametrize(
    ("facts", "problem"),
    [
        ({"findings": {"typo": 1}}, "typo is not one of"),
        ({"findings": {"bug": "two"}}, "takes a count"),
        ({"notes": [{"kind": "praise", "text": "All went well"}]}, "kind is not one of"),
        ({"notes": [{"kind": "surprise", "text": " "}]}, "expected a sentence"),
        ({"notes": [{"kind": "surprise", "text": "x"}] * 6}, "5 at most"),
        ({"profile": "epic"}, "profile is not one of"),
        ({"commits": {".": ["1234567"]}}, "is not in"),
        ({"tags": ["perf"]}, "tags is not one of"),
    ],
)
def test_facts_that_cannot_be_counted_are_refused(
    project: Path, session: Path, capsys: pytest.CaptureFixture[str], facts: dict, problem: str
) -> None:
    assert _add("4", **facts) == 2
    assert problem in capsys.readouterr().out
    assert not (project / "docs/codewright/history.jsonl").exists()


def test_a_milestone_already_recorded_is_refused(project: Path, session: Path) -> None:
    assert [_add("4"), _add("04")] == [0, 2]
    assert len(_read_history(project)) == 1


def test_facts_are_kept_when_the_transcripts_cannot_be_read(project: Path) -> None:
    assert _add("4") == 0
    [record] = _read_history(project)
    assert record["title"] == "Import contacts"
    assert "no transcript" in record["not_measured"]


def test_the_config_can_name_another_file(project: Path, session: Path) -> None:
    config: Path = project / ".claude/codewright.json"
    config.write_text(json.dumps({"paths": {"status": "s.md", "history": "notes/milestones.jsonl"}}))
    assert _add("4") == 0
    assert (project / "notes/milestones.jsonl").is_file()


def test_import_records_finished_milestones_once(project: Path, session: Path) -> None:
    (project / "docs/codewright").mkdir(parents=True)
    (project / "docs/codewright/plan.md").write_text("### Step 04 \u2014 Import contacts (D3, `fix`)\n")
    _write_role(session, "a", "coder", [_entry("user", 10, "x"), _hand_back(12, "step-04-build-report.md")])
    _write_role(session, "b", "coder", [_entry("user", 20, "x"), _hand_back(22, "stage-2-step-04-plan.md")])
    _write_role(session, "c", "coder", [_entry("user", 30, "x"), _hand_back(32, "milestone-05-plan.md")])
    assert [main(["import", "--except", "5"]), main(["import", "--except", "5"])] == [0, 0]
    first, second = _read_history(project)
    assert (first["milestone"], first["title"], first["profile"]) == ("4", "Import contacts", "fix")
    assert (first["started"], first["closed"]) == ("2026-12-20T10:10:00Z", "2026-12-20T10:12:00Z")
    assert (second["milestone"], second["plan_stage"], second["imported"]) == ("4", 2, True)
    assert "title" not in second


def test_import_finds_a_resumed_session_that_does_not_name_its_agent(project: Path, session: Path, other_session: Path) -> None:
    _write_jsonl(other_session.with_suffix(".jsonl"), [_entry("user", 40, "go")])
    _write_role(other_session, "d", "coder", [_entry("user", 40, "x"), _hand_back(41, "milestone-06-plan.md")])
    main(["import"])
    assert [record["milestone"] for record in _read_history(project)] == ["6"]


STAGED_PLAN = """## Stage 1 \u2014 Contacts
4. **Import contacts** (`fix`). Reads the file.
5. **Export contacts** (`mechanical`, proved
   by a diff). Writes it.
## Stage 2 \u2014 Groups
### Stage 2 \u2014 the steps
5. **Merge groups** (`feature`). Joins two.
## Rules
5. **Ask first**. Always.
"""


@pytest.fixture
def staged_project(project: Path, session: Path) -> Path:
    (project / "docs/codewright").mkdir(parents=True)
    (project / "docs/codewright/plan.md").write_text(STAGED_PLAN)
    _write_role(session, "a", "coder", [_entry("user", 10, "x"), _hand_back(12, "step-05-build-report.md")])
    _write_role(session, "b", "coder", [_entry("user", 20, "x"), _hand_back(22, "stage-2-step-05-plan.md")])
    return project


def test_import_reads_titles_from_the_numbered_list_of_each_stage(staged_project: Path) -> None:
    main(["import"])
    first, second = _read_history(staged_project)
    assert (first["title"], first["profile"]) == ("Export contacts", "mechanical")
    assert (second["plan_stage"], second["title"], second["profile"]) == (2, "Merge groups", "feature")


def test_import_can_leave_out_a_milestone_of_one_stage(staged_project: Path, capsys: pytest.CaptureFixture[str]) -> None:
    main(["import", "--except", "stage-2-5"])
    [record] = _read_history(staged_project)
    assert "plan_stage" not in record
    main(["import"])
    assert capsys.readouterr().out.rstrip().endswith(": stage-2-5")


def test_a_number_without_its_stage_is_left_out_of_every_stage(staged_project: Path) -> None:
    main(["import", "--except", "5"])
    assert _read_history(staged_project) == []


def test_a_numbered_list_is_ignored_in_a_stage_whose_milestones_have_headings(project: Path, session: Path) -> None:
    (project / "docs/codewright").mkdir(parents=True)
    plan: str = "## Stage 1\n### Step 4 \u2014 Import contacts\n4. **Ask first**. Always.\n5. **Then write**.\n"
    (project / "docs/codewright/plan.md").write_text(plan)
    _write_role(session, "a", "coder", [_entry("user", 10, "x"), _hand_back(12, "step-04-plan.md")])
    _write_role(session, "b", "coder", [_entry("user", 20, "x"), _hand_back(22, "step-05-plan.md")])
    main(["import"])
    assert [record.get("title") for record in _read_history(project)] == ["Import contacts", None]
