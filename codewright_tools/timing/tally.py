import re
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime

from codewright_tools.timing.activity import Activity, classify_command, is_wait
from codewright_tools.timing.transcripts import Transcript, list_blocks, parse_moment, read_messages

LONGEST_COUNTED_GAP_SECONDS = 600
SLOW_CALL_SECONDS = 15
MOVED_TO_BACKGROUND = "moved to the background"
STARTED_IN_BACKGROUND = "running in background"
LEADING_ASSIGNMENTS: re.Pattern[str] = re.compile(r"^(?:\w+=(?:\$\([^)]*\)|[^\s;]+)[\s;]+)+")


@dataclass(frozen=True)
class SlowCall:
    seconds: float
    role: str
    activity: Activity
    description: str


@dataclass
class TimeTally:
    seconds: dict[str, Counter[Activity]] = field(default_factory=dict)
    slow_calls: list[SlowCall] = field(default_factory=list)

    def add_time(self, role: str, activity: Activity, seconds: float) -> None:
        self.seconds.setdefault(role, Counter())[activity] += seconds


def describe_call(call: dict) -> str:
    if description := call.get("description"):
        return description
    one_line: str = " ".join(call.get("command", "").split())
    return LEADING_ASSIGNMENTS.sub("", one_line)


class TranscriptTimer:
    """Assigns each gap between two messages to what filled it. A loop that waits belongs to the command it waits for."""

    def __init__(self, role: str, suites: re.Pattern[str] | None, tally: TimeTally) -> None:
        self._role = role
        self._suites = suites
        self._tally = tally
        self._calls: dict[str, dict] = {}
        self._awaited = Activity.WAITING

    def time_message(self, entry: dict, gap: float, is_counted: bool) -> None:
        if entry["type"] == "assistant":
            self._calls.update({block["id"]: block for block in list_blocks(entry, "tool_use")})
            if is_counted and gap <= LONGEST_COUNTED_GAP_SECONDS:
                self._tally.add_time(self._role, Activity.MODEL, gap)
            return
        for result in list_blocks(entry, "tool_result"):
            call: dict | None = self._calls.pop(result["tool_use_id"], None)
            if call is not None:
                seconds: float = min(gap, LONGEST_COUNTED_GAP_SECONDS)
                self._time_call(call, str(result.get("content")), seconds, is_counted)
                gap = 0

    def _time_call(self, call: dict, output: str, seconds: float, is_counted: bool) -> None:
        activity: Activity = self._find_activity(call, output)
        if not is_counted:
            return
        self._tally.add_time(self._role, activity, seconds)
        if seconds >= SLOW_CALL_SECONDS:
            description: str = describe_call(call["input"])
            slow_call: SlowCall = SlowCall(seconds, self._role, activity, description)
            self._tally.slow_calls.append(slow_call)

    def _find_activity(self, call: dict, output: str) -> Activity:
        if call["name"] != "Bash":
            return Activity.OTHER
        command: str = call["input"].get("command", "")
        activity: Activity = classify_command(command, self._suites)
        if is_wait(command):
            return self._awaited if activity is Activity.WAITING else activity
        if MOVED_TO_BACKGROUND in output or STARTED_IN_BACKGROUND in output:
            self._awaited = activity
        return activity


def tally_session(
    transcripts: list[Transcript],
    suites: re.Pattern[str] | None,
    since: datetime | None,
    until: datetime | None = None,
) -> TimeTally:
    tally: TimeTally = TimeTally()
    seen: set[str] = set()
    for transcript in transcripts:
        timer: TranscriptTimer = TranscriptTimer(transcript.role, suites, tally)
        previous: datetime | None = None
        for entry in read_messages(transcript.path, seen):
            moment: datetime = parse_moment(entry["timestamp"])
            gap: float = max(0.0, (moment - (previous or moment)).total_seconds())
            is_counted: bool = (since is None or moment >= since) and (until is None or moment <= until)
            timer.time_message(entry, gap, is_counted)
            previous = moment
    return tally
