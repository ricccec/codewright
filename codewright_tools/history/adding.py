from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

from codewright_tools.history.commit_facts import describe_commits
from codewright_tools.history.errors import HistoryError
from codewright_tools.history.history_file import MilestoneRecord, find_history_path, read_history, read_name, write_history
from codewright_tools.history.lead_facts import LeadFacts, read_lead_facts
from codewright_tools.history.milestone_names import MilestoneName
from codewright_tools.history.project_roles import RoleRun, is_older, list_role_runs
from codewright_tools.history.records import describe_period, describe_work
from codewright_tools.history.work import Window
from codewright_tools.review.project_config import list_artifact_paths, read_project_config
from codewright_tools.timing.activity import load_suites_pattern
from codewright_tools.timing.transcripts import LEAD_ROLE, NoTranscriptError, Transcript, find_project_transcripts


def find_milestone_name(milestone: str, runs: list[RoleRun]) -> MilestoneName:
    return next((run.name for run in reversed(runs) if run.name and run.name.milestone == milestone), MilestoneName(milestone))


def measure_milestone(milestone: str, checkout: Path, config_folder: Path, session: str, window: Window) -> MilestoneRecord:
    """The period and the work. When the transcripts cannot be read, the period alone and the reason."""
    try:
        transcripts: list[Transcript] = find_project_transcripts(config_folder, session)
        runs: list[RoleRun] = [run for run in list_role_runs(transcripts, window.start) if run.active.end >= window.start]
        leads: list[Transcript] = [item for item in transcripts if item.role == LEAD_ROLE and not is_older(item, window.start)]
        name: MilestoneName = find_milestone_name(milestone, runs)
        work: MilestoneRecord = describe_work(name, runs, leads, load_suites_pattern(checkout), window)
        return {**describe_period(name, window), **work}
    except (NoTranscriptError, OSError, ValueError, KeyError, TypeError, AttributeError) as problem:
        reason: str = f"{type(problem).__name__}: {problem}"
        return {**describe_period(MilestoneName(milestone), window), "not_measured": reason}


def add_milestone(
    milestone: str, since: datetime, facts_path: Path, checkout: Path, config_folder: Path, session: str
) -> tuple[Path, MilestoneRecord]:
    history_path: Path = find_history_path(checkout)
    records: list[MilestoneRecord] = read_history(history_path)
    facts, commits = read_lead_facts(facts_path)
    now: datetime = datetime.now(timezone.utc)
    if since >= now:
        raise HistoryError("--since is in the future")
    artifacts: frozenset[PurePosixPath] = list_artifact_paths(read_project_config(checkout))
    changes: dict[str, object] = describe_commits(commits, checkout, artifacts)
    window: Window = Window(since, now)
    measured: MilestoneRecord = measure_milestone(milestone, checkout, config_folder, session, window)
    if read_name(measured) in map(read_name, records):
        raise HistoryError(f"milestone {milestone} is already in {history_path}: delete its line to record it again")
    record: MilestoneRecord = join_facts(measured, facts, changes)
    write_history(history_path, [*records, record])
    return history_path, record


def join_facts(measured: MilestoneRecord, facts: LeadFacts, changes: dict[str, object]) -> MilestoneRecord:
    return {
        "milestone": measured["milestone"],
        "title": facts["title"],
        "profile": facts["profile"],
        **measured,
        **changes,
        "findings": facts["findings"],
        "notes": facts["notes"],
    }
