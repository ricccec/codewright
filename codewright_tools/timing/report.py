from collections import Counter

from codewright_tools.timing.activity import Activity
from codewright_tools.timing.tally import SLOW_CALL_SECONDS, SlowCall, TimeTally

SECONDS_PER_MINUTE = 60
MINUTES_PER_HOUR = 60
SHORTEST_TIME_WORTH_JUDGING_SECONDS = 30 * SECONDS_PER_MINUTE
STANDS_OUT_SHARE = 1 / 3
NOTABLE_SHARE = 1 / 5
STANDS_OUT_MARKER = "🔴"
NOTABLE_MARKER = "🟡"
LEGEND = f"{STANDS_OUT_MARKER} a third or more · {NOTABLE_MARKER} a fifth or more"
NO_TIME = "·"
SLOWEST_CALLS_SHOWN = 5
LONGEST_DESCRIPTION = 90
ALL_ROLES = "**all**"


def format_duration(seconds: float) -> str:
    hours, minutes = divmod(round(seconds / SECONDS_PER_MINUTE), MINUTES_PER_HOUR)
    return f"{hours}h {minutes:02}m" if hours else f"{minutes}m"


def is_worth_judging(seconds: Counter[Activity]) -> bool:
    return seconds.total() >= SHORTEST_TIME_WORTH_JUDGING_SECONDS


def find_share(seconds: Counter[Activity], activity: Activity) -> float:
    total: float = seconds.total()
    return seconds[activity] / total if total else 0.0


def choose_marker(share: float) -> str:
    if share >= STANDS_OUT_SHARE:
        return f"{STANDS_OUT_MARKER} "
    return f"{NOTABLE_MARKER} " if round(share, 2) >= NOTABLE_SHARE else ""


def format_share(seconds: Counter[Activity], activity: Activity) -> str:
    share: float = find_share(seconds, activity)
    percentage: str = f"{share:.0%}"
    if percentage == "0%":
        return NO_TIME
    is_marked: bool = activity is not Activity.MODEL and is_worth_judging(seconds)
    return f"{choose_marker(share)}{percentage}" if is_marked else percentage


def order_columns(rows: list[Counter[Activity]], total: Counter[Activity]) -> list[Activity]:
    """The model first, then the commands from the costliest, then the rest. Leaves out what every row shows as none."""
    commands: list[Activity] = [activity for activity in Activity if activity not in (Activity.MODEL, Activity.OTHER)]
    by_cost: list[Activity] = sorted(commands, key=lambda activity: -total[activity])
    columns: list[Activity] = [Activity.MODEL, *by_cost, Activity.OTHER]
    return [column for column in columns if any(format_share(row, column) != NO_TIME for row in rows)]


def format_line(cells: list[str]) -> str:
    return f"| {' | '.join(cells)} |"


def render_table(tally: TimeTally, total: Counter[Activity]) -> list[str]:
    roles: list[tuple[str, Counter[Activity]]] = sorted(tally.seconds.items(), key=lambda item: -item[1].total())
    named_rows: list[tuple[str, Counter[Activity]]] = [*roles, (ALL_ROLES, total)]
    columns: list[Activity] = order_columns([seconds for _, seconds in named_rows], total)
    header: str = format_line(["role", "time", *(column.value for column in columns)])
    divider: str = "|---" * (len(columns) + 2) + "|"
    rows: list[str] = [
        format_line([name, format_duration(seconds.total()), *(format_share(seconds, column) for column in columns)])
        for name, seconds in named_rows
    ]
    return [header, divider, *rows]


def format_call(call: SlowCall) -> str:
    description: str = call.description[:LONGEST_DESCRIPTION].replace("|", "\\|")
    return f"- {call.seconds:.0f} s, {call.role}, {call.activity.value}: {description}"


def render_slow_calls(calls: list[SlowCall]) -> list[str]:
    counts: Counter[Activity] = Counter(call.activity for call in calls)
    slow_counts: str = ", ".join(f"{count} {activity.value}" for activity, count in counts.most_common()) or "none"
    slowest: list[SlowCall] = sorted(calls, key=lambda call: -call.seconds)[:SLOWEST_CALLS_SHOWN]
    return [f"calls of {SLOW_CALL_SECONDS} s or more: {slow_counts}", "slowest:", *map(format_call, slowest)]


def judge_time(total: Counter[Activity]) -> str:
    if not is_worth_judging(total):
        return f"NOTHING STANDS OUT: only {format_duration(total.total())} of work, too little to judge"
    commands: Counter[Activity] = Counter({key: value for key, value in total.items() if key is not Activity.MODEL})
    activity, seconds = commands.most_common(1)[0] if commands else (Activity.OTHER, 0.0)
    share: float = find_share(total, activity)
    if share < STANDS_OUT_SHARE:
        return f"NOTHING STANDS OUT: the largest cost after the model is {activity.value}, {share:.0%}"
    spent: str = f"{format_duration(seconds)} of {format_duration(total.total())}"
    return f"{STANDS_OUT_MARKER} STANDS OUT: {activity.value} took {share:.0%} of the time, {spent}"


def render_report(tally: TimeTally) -> str:
    total: Counter[Activity] = sum(tally.seconds.values(), Counter())
    table: list[str] = render_table(tally, total)
    has_markers: bool = any(marker in line for line in table for marker in (STANDS_OUT_MARKER, NOTABLE_MARKER))
    legend: list[str] = ["", LEGEND] if has_markers else []
    return "\n".join([judge_time(total), "", *table, *legend, "", *render_slow_calls(tally.slow_calls)])
