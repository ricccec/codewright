from dataclasses import dataclass
from enum import IntEnum


class Verdict(IntEnum):
    NOT_APPLICABLE = 0
    PASS = 1
    WARN = 2
    FAIL = 3


VERDICT_LABELS: dict[Verdict, str] = {
    Verdict.NOT_APPLICABLE: "N/A",
    Verdict.PASS: "PASS",
    Verdict.WARN: "WARN",
    Verdict.FAIL: "FAIL",
}


@dataclass(frozen=True)
class RuleResult:
    rule_id: str
    section: str
    verdict: Verdict
    evidence: tuple[str, ...]


def summarize_rule(
    rule_id: str,
    section: str,
    severity: Verdict,
    violations: list[str],
    checked_count: int,
    unit: str,
) -> RuleResult:
    if checked_count == 0:
        return RuleResult(rule_id, section, Verdict.NOT_APPLICABLE, (f"no {unit} in scope",))
    if violations:
        unique_violations: tuple[str, ...] = tuple(dict.fromkeys(violations))
        return RuleResult(rule_id, section, severity, unique_violations)
    return RuleResult(rule_id, section, Verdict.PASS, (f"{checked_count} {unit} checked",))
