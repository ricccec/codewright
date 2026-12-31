"""The roles of a project's sessions, grouped by the milestone they worked on."""

from dataclasses import dataclass
from datetime import datetime

from codewright_tools.history.milestone_names import MilestoneName, find_reported_milestone
from codewright_tools.history.work import Window
from codewright_tools.timing.transcripts import LEAD_ROLE, Transcript, parse_moment, read_messages


@dataclass(frozen=True)
class RoleRun:
    transcript: Transcript
    name: MilestoneName | None
    active: Window


def find_active_window(transcript: Transcript) -> Window | None:
    moments: list[datetime] = [parse_moment(entry["timestamp"]) for entry in read_messages(transcript.path)]
    return Window(min(moments), max(moments)) if moments else None


def select_active(leads: list[Transcript], active: dict[Transcript, Window], window: Window) -> list[Transcript]:
    return [lead for lead in leads if lead in active and active[lead].overlaps(window)]


def find_active_windows(transcripts: list[Transcript]) -> dict[Transcript, Window]:
    windows: dict[Transcript, Window | None] = {transcript: find_active_window(transcript) for transcript in transcripts}
    return {transcript: window for transcript, window in windows.items() if window is not None}


def list_role_runs(transcripts: list[Transcript], since: datetime | None = None) -> list[RoleRun]:
    runs: list[RoleRun] = []
    for transcript in transcripts:
        if transcript.role == LEAD_ROLE or is_older(transcript, since):
            continue
        active: Window | None = find_active_window(transcript)
        if active is not None:
            runs.append(RoleRun(transcript, find_reported_milestone(transcript), active))
    return runs


def is_older(transcript: Transcript, since: datetime | None) -> bool:
    return since is not None and transcript.path.stat().st_mtime < since.timestamp()


def list_milestones_beside(milestone: str, runs: list[RoleRun], window: Window) -> list[str]:
    """The other milestones worked on in the window: the lead's own time in it is theirs too."""
    overlapping: list[RoleRun] = [run for run in runs if run.active.overlaps(window)]
    return sorted({run.name.milestone for run in overlapping if run.name and run.name.milestone != milestone})
