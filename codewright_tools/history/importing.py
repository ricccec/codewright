"""Records of milestones finished before the history was kept, from the transcripts that are left."""

import re
from pathlib import Path
from typing import TypeAlias

from codewright_tools.history.history_file import MilestoneRecord, find_history_path, read_history, read_name, write_history
from codewright_tools.history.milestone_names import MilestoneName
from codewright_tools.history.plan_titles import PlanEntries, find_plan_entry, read_plan_entries
from codewright_tools.history.project_roles import RoleRun, find_active_windows, list_role_runs, select_active
from codewright_tools.history.records import describe_period, describe_work
from codewright_tools.history.work import Window
from codewright_tools.review.project_config import read_project_config
from codewright_tools.timing.activity import load_suites_pattern
from codewright_tools.timing.transcripts import LEAD_ROLE, Transcript, find_project_transcripts

PLAN_KEYS = ("master_plan", "refactor_plan")

RunsByMilestone: TypeAlias = dict[MilestoneName, list[RoleRun]]


def group_by_milestone(runs: list[RoleRun]) -> RunsByMilestone:
    grouped: RunsByMilestone = {}
    for run in runs:
        if run.name is not None:
            grouped.setdefault(run.name, []).append(run)
    return dict(sorted(grouped.items(), key=lambda item: min(run.active.start for run in item[1])))


def list_master_plans(checkout: Path) -> list[Path]:
    paths: object = read_project_config(checkout).get("paths")
    return [checkout / str(paths[key]) for key in PLAN_KEYS if key in paths] if isinstance(paths, dict) else []


def is_left_out(name: MilestoneName, unfinished: list[MilestoneName]) -> bool:
    """A number given without its stage leaves out that milestone in every stage."""
    return name in unfinished or MilestoneName(name.milestone) in unfinished


def import_milestones(unfinished: list[MilestoneName], checkout: Path, config_folder: Path, session: str) -> tuple[Path, list[MilestoneRecord]]:
    history_path: Path = find_history_path(checkout)
    records: list[MilestoneRecord] = read_history(history_path)
    known: set[MilestoneName] = {read_name(record) for record in records}
    transcripts: list[Transcript] = find_project_transcripts(config_folder, session)
    leads: list[Transcript] = [transcript for transcript in transcripts if transcript.role == LEAD_ROLE]
    lead_windows: dict[Transcript, Window] = find_active_windows(leads)
    runs: list[RoleRun] = list_role_runs(transcripts)
    entries: PlanEntries = read_plan_entries(list_master_plans(checkout))
    suites: re.Pattern[str] | None = load_suites_pattern(checkout)
    imported: list[MilestoneRecord] = []
    for name, own_runs in group_by_milestone(runs).items():
        if name in known or is_left_out(name, unfinished):
            continue
        window: Window = Window(min(run.active.start for run in own_runs), max(run.active.end for run in own_runs))
        others: list[RoleRun] = [run for run in runs if run.name and run.name.milestone != name.milestone]
        work: MilestoneRecord = describe_work(name, [*own_runs, *others], select_active(leads, lead_windows, window), suites, window)
        imported.append({**describe_period(name, window), **find_plan_entry(name, entries), "imported": True, **work})
    write_history(history_path, sorted([*records, *imported], key=lambda record: str(record["closed"])))
    return history_path, imported
