from dataclasses import replace
from pathlib import Path

from codewright_tools.review.findings import RuleResult, Verdict
from codewright_tools.review.project_config import CONFIG_RELATIVE_PATH, read_project_config
from codewright_tools.review.rule_statements import RULE_STATEMENTS

DISABLED_RULES_KEY = "checker_disable"
DISABLED_EVIDENCE = f"disabled by {DISABLED_RULES_KEY} in {CONFIG_RELATIVE_PATH}"


def read_disabled_entries(config: dict[str, object]) -> list[object]:
    entries: object = config.get(DISABLED_RULES_KEY, [])
    if not isinstance(entries, list):
        raise ValueError(f"{CONFIG_RELATIVE_PATH}: {DISABLED_RULES_KEY} must be a list of rule IDs")
    return entries


def load_disabled_rule_ids(directory: Path) -> frozenset[str]:
    config: dict[str, object] = read_project_config(directory)
    entries: list[object] = read_disabled_entries(config)
    unknown: list[str] = sorted(str(entry) for entry in entries if entry not in RULE_STATEMENTS)
    if unknown:
        raise ValueError(f"{CONFIG_RELATIVE_PATH}: {DISABLED_RULES_KEY} names unknown rules: {', '.join(unknown)}")
    return frozenset(str(entry) for entry in entries)


def mark_rule_disabled(result: RuleResult) -> RuleResult:
    return replace(result, verdict=Verdict.NOT_APPLICABLE, evidence=(DISABLED_EVIDENCE,))


def mark_disabled_rules(results: list[RuleResult], disabled_rule_ids: frozenset[str]) -> list[RuleResult]:
    return [mark_rule_disabled(result) if result.rule_id in disabled_rule_ids else result for result in results]
