"""What only the lead knows about a milestone, checked so that the history can be counted later."""

import json
from pathlib import Path
from typing import TypeAlias

from codewright_tools.history.commit_facts import CommitsByRepository
from codewright_tools.history.errors import HistoryError

PROFILES = ("feature", "fix", "mechanical", "refactor")
FINDING_KINDS = ("bug", "missing test", "convention", "design", "outside the plan", "docs")
NOTE_KINDS = ("plan changed", "surprise", "slowdown", "workaround", "user correction")
FACT_KEYS = ("title", "profile", "commits", "findings", "notes")
NOTE_KEYS = ("kind", "change", "text")
MOST_NOTES = 5
LONGEST_TEXT = 300

LeadFacts: TypeAlias = dict[str, object]


def refuse_unless(is_valid: bool, problem: str) -> None:
    if not is_valid:
        raise HistoryError(problem)


def is_count(value: object) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def check_text(name: str, text: object) -> None:
    refuse_unless(isinstance(text, str) and bool(text.strip()), f"{name}: expected a sentence")
    refuse_unless(len(str(text)) <= LONGEST_TEXT, f"{name}: over {LONGEST_TEXT} characters")


def check_keys(name: str, value: object, allowed: tuple[str, ...]) -> None:
    refuse_unless(isinstance(value, dict), f"{name}: expected an object")
    unknown: list[str] = sorted(set(value) - set(allowed))  # type: ignore[arg-type]
    refuse_unless(not unknown, f"{name}: {', '.join(unknown)} is not one of: {', '.join(allowed)}")


def check_findings(findings: object) -> None:
    check_keys("findings", findings, FINDING_KINDS)
    refuse_unless(all(is_count(count) for count in findings.values()), "findings: each kind takes a count")  # type: ignore[attr-defined]


def check_note(note: object) -> None:
    check_keys("notes", note, NOTE_KEYS)
    assert isinstance(note, dict)
    refuse_unless(note.get("kind") in NOTE_KINDS, f"notes: kind is not one of: {', '.join(NOTE_KINDS)}")
    refuse_unless("change" not in note or is_count(note["change"]), "notes: change is the number of a change")
    check_text("notes: text", note.get("text"))


def check_notes(notes: object) -> None:
    refuse_unless(isinstance(notes, list), "notes: expected a list")
    refuse_unless(len(notes) <= MOST_NOTES, f"notes: {MOST_NOTES} at most, the ones worth remembering")  # type: ignore[arg-type]
    for note in notes:  # type: ignore[attr-defined]
        check_note(note)


def check_commits(commits: object) -> None:
    problem: str = 'commits: expected the commits of each repository, such as {".": ["1a2b3c4"]}'
    refuse_unless(isinstance(commits, dict), problem)
    for revisions in commits.values():  # type: ignore[attr-defined]
        refuse_unless(isinstance(revisions, list) and all(isinstance(revision, str) for revision in revisions), problem)


def read_lead_facts(path: Path) -> tuple[LeadFacts, CommitsByRepository]:
    facts: LeadFacts = json.loads(path.read_text(encoding="utf-8"))
    check_keys("facts", facts, FACT_KEYS)
    missing: list[str] = [key for key in FACT_KEYS if key not in facts]
    refuse_unless(not missing, f"facts: missing {', '.join(missing)}")
    check_text("title", facts["title"])
    refuse_unless(facts["profile"] in PROFILES, f"profile is not one of: {', '.join(PROFILES)}")
    check_findings(facts["findings"])
    check_notes(facts["notes"])
    check_commits(facts["commits"])
    commits: CommitsByRepository = facts.pop("commits")  # type: ignore[assignment]
    return facts, commits
