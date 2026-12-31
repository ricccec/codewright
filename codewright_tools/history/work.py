"""What the lead and the roles of one milestone spent: time, tokens and FIX rounds, read from their transcripts."""

import re
from collections import Counter
from collections.abc import Iterator
from dataclasses import dataclass, field
from datetime import datetime
from typing import TypeAlias

from codewright_tools.timing.activity import Activity
from codewright_tools.timing.tally import TimeTally, tally_session
from codewright_tools.timing.transcripts import LEAD_ROLE, Transcript, list_blocks, parse_moment, read_messages

MODEL_FAMILIES = ("opus", "sonnet", "haiku", "fable")
OTHER_FAMILY = "other"
SECONDS_PER_MINUTE = 60
FIX_MESSAGE: re.Pattern[str] = re.compile(
    r"\bFIX (plan|prepare-plan|prepare|tests|build|refactor)\b([^\n]{0,40}?) round (\d+)"
)

TokenCounts: TypeAlias = Counter[str]
TokensByModel: TypeAlias = dict[str, TokenCounts]


@dataclass(frozen=True)
class Window:
    start: datetime
    end: datetime

    def contains(self, moment: datetime) -> bool:
        return self.start <= moment <= self.end

    def overlaps(self, other: "Window") -> bool:
        return self.start <= other.end and other.start <= self.end


@dataclass
class RoleUsage:
    spawns: int = 0
    tokens: TokensByModel = field(default_factory=dict)


@dataclass
class MilestoneWork:
    time: TimeTally
    usage: dict[str, RoleUsage] = field(default_factory=dict)
    fix_rounds: set[tuple[str, str, str]] = field(default_factory=set)

    def count_fix_rounds(self) -> Counter[str]:
        return Counter(stage for stage, _, _ in self.fix_rounds)

    def list_minutes(self, role: str) -> dict[str, int]:
        seconds: Counter[Activity] = self.time.seconds.get(role, Counter())
        minutes: dict[str, int] = {activity.value: round(seconds[activity] / SECONDS_PER_MINUTE) for activity in Activity}
        return {activity: count for activity, count in minutes.items() if count}


def find_model_family(model: str) -> str:
    return next((family for family in MODEL_FAMILIES if family in model), OTHER_FAMILY)


def count_tokens(responses: list[dict]) -> TokensByModel:
    tokens: TokensByModel = {}
    for response in responses:
        usage: dict = response.get("usage") or {}
        counts: TokenCounts = tokens.setdefault(find_model_family(response.get("model", "")), Counter())
        counts["output"] += usage.get("output_tokens", 0)
        counts["input"] += usage.get("input_tokens", 0) + usage.get("cache_creation_input_tokens", 0)
        counts["cached"] += usage.get("cache_read_input_tokens", 0)
    return {family: counts for family, counts in tokens.items() if counts.total()}


def list_received_texts(entry: dict) -> list[str]:
    content: str | list = entry["message"].get("content") or []
    return [content] if isinstance(content, str) else [block["text"] for block in list_blocks(entry, "text")]


def add_transcript(transcript: Transcript, entries: list[dict], work: MilestoneWork) -> None:
    usage: RoleUsage = work.usage.setdefault(transcript.role, RoleUsage())
    usage.spawns += 1
    for family, counts in count_tokens(list_responses(entries)).items():
        usage.tokens.setdefault(family, Counter()).update(counts)
    if transcript.role != LEAD_ROLE:
        received: list[str] = [text for entry in entries if entry["type"] == "user" for text in list_received_texts(entry)]
        work.fix_rounds.update(match for text in received for match in FIX_MESSAGE.findall(text))


def list_responses(entries: list[dict]) -> list[dict]:
    """One per response of the model: the transcript repeats a response for each of its blocks, the last one complete."""
    by_id: dict[str, dict] = {entry["message"]["id"]: entry["message"] for entry in entries if entry["type"] == "assistant"}
    return list(by_id.values())


def measure_work(transcripts: list[Transcript], suites: re.Pattern[str] | None, window: Window) -> MilestoneWork:
    time: TimeTally = tally_session(transcripts, suites, window.start, window.end)
    work: MilestoneWork = MilestoneWork(time)
    seen: set[str] = set()
    for transcript in transcripts:
        messages: Iterator[dict] = read_messages(transcript.path, seen)
        entries: list[dict] = [entry for entry in messages if window.contains(parse_moment(entry["timestamp"]))]
        if entries:
            add_transcript(transcript, entries, work)
    return work
