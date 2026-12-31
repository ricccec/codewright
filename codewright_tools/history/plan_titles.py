"""The title and profile a master plan gives a milestone, in its heading or in a stage's numbered list."""

import re
from collections.abc import Iterator
from pathlib import Path
from typing import TypeAlias

from codewright_tools.history.lead_facts import PROFILES
from codewright_tools.history.milestone_names import MilestoneName
from codewright_tools.streams.registry import MILESTONE_NUMBER_PATTERN, normalize_milestone

ANY_HEADING: re.Pattern[str] = re.compile(r"^(#+)\s")
STAGE_HEADING: re.Pattern[str] = re.compile(r"^#+\s*stage\s+(\d+)\b", re.IGNORECASE)
MILESTONE_HEADING: re.Pattern[str] = re.compile(
    rf"^#+\s*(?:step|milestone)\s+({MILESTONE_NUMBER_PATTERN})\s*(?:—|–|:|-)\s*(.+)$", re.IGNORECASE
)
LIST_ITEM: re.Pattern[str] = re.compile(rf"^({MILESTONE_NUMBER_PATTERN})\.\s+\*\*(.+?)\*\*(.*)$")
LAST_PARENTHESIS: re.Pattern[str] = re.compile(r"\s*\(([^()]*)\)\s*$")
OPENING_PARENTHESIS: re.Pattern[str] = re.compile(r"^\s*\(([^()]*)")

PlanEntry: TypeAlias = dict[str, object]
PlanEntries: TypeAlias = dict[MilestoneName, PlanEntry]
NamedEntry: TypeAlias = tuple[MilestoneName, PlanEntry]


def build_entry(title: str, parenthesis: re.Match[str] | None) -> PlanEntry:
    profile: str | None = next((name for name in PROFILES if parenthesis and f"`{name}`" in parenthesis[1]), None)
    return {"title": title, "profile": profile} if profile else {"title": title}


def parse_heading_entry(heading: str) -> PlanEntry:
    return build_entry(LAST_PARENTHESIS.sub("", heading).strip(), LAST_PARENTHESIS.search(heading))


def pair_lines_with_stages(lines: list[str]) -> Iterator[tuple[int | None, str]]:
    """A stage lasts until a heading of its own level or above it."""
    stage: int | None = None
    stage_level: int = 0
    for line in lines:
        if heading := ANY_HEADING.match(line):
            level: int = len(heading[1])
            is_outside: bool = stage is None or level <= stage_level
            if stage_heading := STAGE_HEADING.match(line):
                stage_level = level if is_outside else stage_level
                stage = int(stage_heading[1])
            elif is_outside:
                stage = None
        yield stage, line


def list_plan_entries(plan: Path) -> list[NamedEntry]:
    """A numbered list counts only in a stage whose milestones have no headings: elsewhere it can be any list."""
    headings: list[NamedEntry] = []
    items: list[NamedEntry] = []
    for stage, line in pair_lines_with_stages(plan.read_text(encoding="utf-8").splitlines()):
        if heading := MILESTONE_HEADING.match(line):
            headings.append((MilestoneName(normalize_milestone(heading[1]), stage), parse_heading_entry(heading[2])))
        elif stage is not None and (item := LIST_ITEM.match(line)):
            entry: PlanEntry = build_entry(item[2], OPENING_PARENTHESIS.match(item[3]))
            items.append((MilestoneName(normalize_milestone(item[1]), stage), entry))
    stages_with_headings: set[int | None] = {name.plan_stage for name, _ in headings}
    return headings + [(name, entry) for name, entry in items if name.plan_stage not in stages_with_headings]


def read_plan_entries(plans: list[Path]) -> PlanEntries:
    """Leaves out a name that two entries use: either could be the one that was built."""
    entries: PlanEntries = {}
    repeated: set[MilestoneName] = set()
    for plan in filter(Path.is_file, plans):
        for name, entry in list_plan_entries(plan):
            if name in entries:
                repeated.add(name)
            entries[name] = entry
    return {name: entry for name, entry in entries.items() if name not in repeated}


def find_plan_entry(name: MilestoneName, entries: PlanEntries) -> PlanEntry:
    """Files name no stage until a plan opens its second one, so a name without a stage means the earliest."""
    if name in entries or name.plan_stage is not None:
        return entries.get(name, {})
    stages: list[int] = [
        known.plan_stage for known in entries if known.milestone == name.milestone and known.plan_stage is not None
    ]
    return entries[MilestoneName(name.milestone, min(stages))] if stages else {}
