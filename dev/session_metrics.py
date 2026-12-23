"""Per-role metrics of codewright sessions, read from Claude Code transcripts.

A snapshot taken before a plugin change and one taken after a few milestones show whether the change
moved what it meant to move: spawns, time, tokens, edits, FIX rounds, questions to the user.
"""

import argparse
import collections
import dataclasses
import datetime
import json
import pathlib
import re
from collections.abc import Iterator

PLUGIN_PREFIX = "codewright:"
DEFAULT_ROOTS_GLOB = ".claude*/projects"
EDITING_TOOLS = frozenset({"Edit", "Write", "MultiEdit", "NotebookEdit"})
FIX_MESSAGE = re.compile(r"\bFIX \w+ \S+ round \d")
NOTHING_TO_PREPARE = "NOTHING TO PREPARE"
LEAD_ROLE_SUFFIX = " (lead)"
IDLE_GAP = datetime.timedelta(minutes=10)
MODEL_FAMILIES = ("opus", "sonnet", "haiku")


@dataclasses.dataclass
class TranscriptTally:
    spawns: int = 0
    active_minutes: float = 0.0
    tool_calls: int = 0
    edits: int = 0
    output_tokens: int = 0
    fresh_input_tokens: int = 0
    cache_read_tokens: int = 0
    fix_rounds: int = 0
    nothing_to_prepare: int = 0
    questions_to_user: int = 0
    output_tokens_by_family: collections.Counter[str] = dataclasses.field(default_factory=collections.Counter)

    def add(self, other: "TranscriptTally") -> None:
        for field in dataclasses.fields(self):
            setattr(self, field.name, getattr(self, field.name) + getattr(other, field.name))


@dataclasses.dataclass(frozen=True)
class Transcript:
    role: str
    path: pathlib.Path


@dataclasses.dataclass
class CountedHistory:
    """What earlier transcripts already contributed: a resumed or copied session repeats their entries."""

    entry_ids: set[str] = dataclasses.field(default_factory=set)
    message_ids: set[str] = dataclasses.field(default_factory=set)

    def claim_entry(self, entry: dict) -> bool:
        if entry["uuid"] in self.entry_ids:
            return False
        self.entry_ids.add(entry["uuid"])
        return True

    def claim_message(self, message: dict) -> bool:
        if message["id"] in self.message_ids:
            return False
        self.message_ids.add(message["id"])
        return True


def read_entries(path: pathlib.Path) -> Iterator[dict]:
    with path.open() as lines:
        for line in lines:
            try:
                yield json.loads(line)
            except json.JSONDecodeError:
                continue


def read_conversation_entries(path: pathlib.Path) -> Iterator[dict]:
    """Bookkeeping entries, such as api-request, carry no uuid, so a copy of one cannot be told from the original."""
    return (entry for entry in read_entries(path) if "uuid" in entry)


def text_of(content: str | list) -> str:
    if isinstance(content, str):
        return content
    return "\n".join(block.get("text", "") for block in content if isinstance(block, dict) and block.get("type") == "text")


def model_family_of(model: str) -> str:
    return next((family for family in MODEL_FAMILIES if family in model), "other")


def active_minutes_between(timestamps: list[datetime.datetime]) -> float:
    ordered = sorted(timestamps)
    active_gaps = (later - earlier for earlier, later in zip(ordered, ordered[1:]) if later - earlier <= IDLE_GAP)
    return sum(active_gaps, datetime.timedelta()).total_seconds() / 60


def lead_role_of(session_path: pathlib.Path) -> str | None:
    for entry in read_entries(session_path):
        setting = entry.get("agentSetting", "")
        if setting.startswith(PLUGIN_PREFIX):
            return setting.removeprefix(PLUGIN_PREFIX) + LEAD_ROLE_SUFFIX
    return None


def find_transcripts(roots: list[pathlib.Path], project_filter: str) -> Iterator[Transcript]:
    for root in roots:
        for project in sorted(root.iterdir()):
            if project_filter not in project.name:
                continue
            for session_path in project.glob("*.jsonl"):
                if lead_role := lead_role_of(session_path):
                    yield Transcript(lead_role, session_path)
            for meta_path in project.glob("*/subagents/*.meta.json"):
                agent_type = json.loads(meta_path.read_text()).get("agentType", "")
                if agent_type.startswith(PLUGIN_PREFIX):
                    yield Transcript(agent_type.removeprefix(PLUGIN_PREFIX), meta_path.with_name(meta_path.name.removesuffix(".meta.json") + ".jsonl"))


def tally_usage(message: dict, tally: TranscriptTally) -> None:
    usage = message.get("usage") or {}
    tally.output_tokens += usage.get("output_tokens", 0)
    tally.fresh_input_tokens += usage.get("input_tokens", 0) + usage.get("cache_creation_input_tokens", 0)
    tally.cache_read_tokens += usage.get("cache_read_input_tokens", 0)
    tally.output_tokens_by_family[model_family_of(message.get("model", ""))] += usage.get("output_tokens", 0)


def tally_tool_calls(message: dict, tally: TranscriptTally) -> None:
    tool_uses = [block for block in message.get("content") or [] if isinstance(block, dict) and block.get("type") == "tool_use"]
    tally.tool_calls += len(tool_uses)
    tally.edits += sum(1 for block in tool_uses if block["name"] in EDITING_TOOLS)


def tally_transcript(transcript: Transcript, history: CountedHistory) -> tuple[TranscriptTally, datetime.datetime | None]:
    """The tally of what is new in the transcript, with no spawn when it repeats another or got no response, and the time it started."""
    tally = TranscriptTally()
    started: datetime.datetime | None = None
    timestamps: list[datetime.datetime] = []
    last_text = ""
    repeats_history = False
    has_response = False
    for entry in read_conversation_entries(transcript.path):
        if stamp := entry.get("timestamp"):
            moment = datetime.datetime.fromisoformat(stamp.replace("Z", "+00:00"))
            started = min(started or moment, moment)
        if not history.claim_entry(entry):
            repeats_history = True
            continue
        if stamp:
            timestamps.append(moment)
        message = entry.get("message") or {}
        if entry.get("type") == "assistant":
            has_response = True
            if history.claim_message(message):
                tally_usage(message, tally)
            tally_tool_calls(message, tally)
            last_text = text_of(message.get("content") or []) or last_text
            if message.get("stop_reason") == "end_turn" and last_text.rstrip().endswith("?"):
                tally.questions_to_user += 1
        elif entry.get("type") == "user":
            tally.fix_rounds += len(FIX_MESSAGE.findall(text_of(message.get("content") or "")))
    tally.spawns = int(has_response and not repeats_history)
    tally.nothing_to_prepare = int(NOTHING_TO_PREPARE in last_text)
    tally.active_minutes = active_minutes_between(timestamps)
    return tally, started


def collect_tallies(transcripts: Iterator[Transcript], since: datetime.datetime | None) -> dict[str, TranscriptTally]:
    tallies: dict[str, TranscriptTally] = collections.defaultdict(TranscriptTally)
    history = CountedHistory()
    for transcript in transcripts:
        tally, started = tally_transcript(transcript, history)
        if since and (started is None or started < since):
            continue
        tallies[transcript.role].add(tally)
    return tallies


def format_report(tallies: dict[str, TranscriptTally]) -> str:
    header = f"{'role':22} {'spawns':>6} {'act min':>8} {'tools':>6} {'edits':>6} {'out k':>7} {'fresh k':>8} {'FIX':>5} {'NTP':>4} {'asks':>5}"
    lines = ["per-spawn averages, except spawns, FIX, NTP (nothing to prepare) and asks, which are totals; act min skips gaps over 10 minutes", header]
    for role, tally in sorted(tallies.items(), key=lambda item: -item[1].spawns):
        per_spawn = max(tally.spawns, 1)
        lines.append(
            f"{role:22} {tally.spawns:6} {tally.active_minutes / per_spawn:8.0f} {tally.tool_calls / per_spawn:6.0f} "
            f"{tally.edits / per_spawn:6.1f} {tally.output_tokens / per_spawn / 1000:7.1f} "
            f"{tally.fresh_input_tokens / per_spawn / 1000:8.0f} {tally.fix_rounds:5} {tally.nothing_to_prepare:4} {tally.questions_to_user:5}"
        )
    family_totals: collections.Counter[str] = sum((tally.output_tokens_by_family for tally in tallies.values()), collections.Counter())
    all_output = max(sum(family_totals.values()), 1)
    lines.append("\noutput tokens by model family: " + ", ".join(f"{family} {count / all_output:.0%}" for family, count in family_totals.most_common()))
    return "\n".join(lines)


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--since", type=datetime.date.fromisoformat, help="only transcripts started on or after this date (YYYY-MM-DD)")
    parser.add_argument("--project", default="", help="only project folders whose name contains this text")
    parser.add_argument("--root", type=pathlib.Path, action="append", help="a projects folder; default every ~/.claude*/projects")
    return parser.parse_args()


def main() -> None:
    arguments = parse_arguments()
    roots: list[pathlib.Path] = arguments.root or sorted(pathlib.Path.home().glob(DEFAULT_ROOTS_GLOB))
    since: datetime.datetime | None = (
        datetime.datetime.combine(arguments.since, datetime.time(), tzinfo=datetime.timezone.utc) if arguments.since else None
    )
    tallies = collect_tallies(find_transcripts(roots, arguments.project), since)
    print(format_report(tallies))


if __name__ == "__main__":
    main()
