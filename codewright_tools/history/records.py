import re
from datetime import datetime, timezone

from codewright_tools.history.history_file import MilestoneRecord
from codewright_tools.history.milestone_names import MilestoneName
from codewright_tools.history.project_roles import RoleRun, list_milestones_beside
from codewright_tools.history.work import MilestoneWork, Window, measure_work
from codewright_tools.timing.transcripts import LEAD_ROLE, Transcript


def format_moment(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def describe_period(name: MilestoneName, window: Window) -> MilestoneRecord:
    stage: MilestoneRecord = {} if name.plan_stage is None else {"plan_stage": name.plan_stage}
    return {"milestone": name.milestone, **stage, "started": format_moment(window.start), "closed": format_moment(window.end)}


def describe_roles(work: MilestoneWork) -> dict[str, object]:
    return {
        role: {
            "spawns": usage.spawns,
            "minutes": work.list_minutes(role),
            "tokens": {family: dict(counts) for family, counts in usage.tokens.items()},
        }
        for role, usage in work.usage.items()
        if role != LEAD_ROLE
    }


def describe_lead(work: MilestoneWork, beside: list[str]) -> dict[str, object]:
    usage = work.usage.get(LEAD_ROLE)
    tokens: dict[str, object] = {family: dict(counts) for family, counts in usage.tokens.items()} if usage else {}
    shared: dict[str, object] = {"shared_with": beside} if beside else {}
    return {"sessions": usage.spawns if usage else 0, "minutes": work.list_minutes(LEAD_ROLE), "tokens": tokens, **shared}


def describe_work(
    name: MilestoneName, runs: list[RoleRun], leads: list[Transcript], suites: re.Pattern[str] | None, window: Window
) -> MilestoneRecord:
    own: list[Transcript] = [run.transcript for run in runs if run.name and run.name.milestone == name.milestone]
    work: MilestoneWork = measure_work([*leads, *own], suites, window)
    beside: list[str] = list_milestones_beside(name.milestone, runs, window)
    fix_rounds: dict[str, int] = dict(work.count_fix_rounds())
    return {"lead": describe_lead(work, beside), "roles": describe_roles(work), "fix_rounds": fix_rounds}
