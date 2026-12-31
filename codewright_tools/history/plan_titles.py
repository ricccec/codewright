"""The title and profile a master plan gives a milestone in its heading."""

import re
from pathlib import Path
from typing import TypeAlias

from codewright_tools.history.lead_facts import PROFILES
from codewright_tools.streams.registry import MILESTONE_NUMBER_PATTERN, normalize_milestone

HEADING: re.Pattern[str] = re.compile(rf"^#+\s*(?:step|milestone)\s+({MILESTONE_NUMBER_PATTERN})\s*(?:—|–|:|-)\s*(.+)$", re.IGNORECASE)
LAST_PARENTHESIS: re.Pattern[str] = re.compile(r"\s*\(([^()]*)\)\s*$")

PlanEntry: TypeAlias = dict[str, object]


def parse_entry(heading: str) -> PlanEntry:
    parenthesis: re.Match[str] | None = LAST_PARENTHESIS.search(heading)
    profile: str | None = next((name for name in PROFILES if parenthesis and f"`{name}`" in parenthesis[1]), None)
    title: str = LAST_PARENTHESIS.sub("", heading) if parenthesis else heading.strip()
    return {"title": title, "profile": profile} if profile else {"title": title}


def read_plan_entries(plans: list[Path]) -> dict[str, PlanEntry]:
    """Leaves out a number that two headings use: either could be the one that was built."""
    entries: dict[str, PlanEntry] = {}
    repeated: set[str] = set()
    for plan in plans:
        for line in plan.read_text(encoding="utf-8").splitlines() if plan.is_file() else []:
            if heading := HEADING.match(line):
                milestone: str = normalize_milestone(heading[1])
                repeated.update({milestone} & entries.keys())
                entries[milestone] = parse_entry(heading[2])
    return {milestone: entry for milestone, entry in entries.items() if milestone not in repeated}
