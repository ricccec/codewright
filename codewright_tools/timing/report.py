from collections import Counter

from codewright_tools.timing.activity import Activity
from codewright_tools.timing.tally import SLOW_CALL_SECONDS, SlowCall, TimeTally

SECONDS_PER_MINUTE = 60
SHORTEST_SESSION_WORTH_JUDGING_MINUTES = 30
STANDS_OUT_SHARE = 1 / 3
SLOWEST_CALLS_SHOWN = 5
LONGEST_DESCRIPTION = 90
ALL_ROLES = "all"


def format_row(name: str, seconds: Counter[Activity]) -> str:
    total: float = seconds.total()
    shares: str = " | ".join(f"{seconds[activity] / total:.0%}" if total else "-" for activity in Activity)
    return f"| {name} | {total / SECONDS_PER_MINUTE:.0f} | {shares} |"


def format_call(call: SlowCall) -> str:
    description: str = call.description[:LONGEST_DESCRIPTION].replace("|", "\\|")
    return f"- {call.seconds:.0f} s, {call.role}, {call.activity.value}: {description}"


def judge_time(total: Counter[Activity]) -> str:
    minutes: float = total.total() / SECONDS_PER_MINUTE
    if minutes < SHORTEST_SESSION_WORTH_JUDGING_MINUTES:
        return f"NOTHING STANDS OUT: only {minutes:.0f} minutes of work, too few to judge"
    commands: Counter[Activity] = Counter({key: value for key, value in total.items() if key is not Activity.MODEL})
    activity, seconds = commands.most_common(1)[0] if commands else (Activity.OTHER, 0.0)
    share: float = seconds / total.total()
    if share < STANDS_OUT_SHARE:
        return f"NOTHING STANDS OUT: the largest cost after the model is {activity.value}, {share:.0%}"
    return f"STANDS OUT: {activity.value} took {share:.0%} of the time, {seconds / SECONDS_PER_MINUTE:.0f} minutes"


def render_report(tally: TimeTally) -> str:
    total: Counter[Activity] = sum(tally.seconds.values(), Counter())
    header: str = "| role | minutes | " + " | ".join(activity.value for activity in Activity) + " |"
    divider: str = "|---" * (len(Activity) + 2) + "|"
    by_time: list[tuple[str, Counter[Activity]]] = sorted(tally.seconds.items(), key=lambda item: -item[1].total())
    rows: list[str] = [format_row(role, seconds) for role, seconds in by_time]
    slowest: list[SlowCall] = sorted(tally.slow_calls, key=lambda call: -call.seconds)[:SLOWEST_CALLS_SHOWN]
    calls: list[str] = [format_call(call) for call in slowest]
    counts: Counter[Activity] = Counter(call.activity for call in tally.slow_calls)
    slow_counts: str = ", ".join(f"{count} {activity.value}" for activity, count in counts.most_common()) or "none"
    table: list[str] = [header, divider, *rows, format_row(ALL_ROLES, total)]
    return "\n".join([*table, "", f"calls of {SLOW_CALL_SECONDS} s or more: {slow_counts}", "slowest:", *calls, "", judge_time(total)])
