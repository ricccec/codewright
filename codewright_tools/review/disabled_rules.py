import json
import subprocess
from dataclasses import replace
from pathlib import Path

from codewright_tools.review.findings import RuleResult, Verdict
from codewright_tools.review.git_access import UTF8, run_git
from codewright_tools.review.rule_statements import RULE_STATEMENTS

CONFIG_RELATIVE_PATH: Path = Path(".claude/codewright.json")
DISABLED_RULES_KEY = "checker_disable"
DISABLED_EVIDENCE = f"disabled by {DISABLED_RULES_KEY} in {CONFIG_RELATIVE_PATH}"


def find_repository_root(directory: Path) -> Path:
    try:
        root_listing: str = run_git(["rev-parse", "--show-toplevel"], directory)
    except subprocess.CalledProcessError:
        return directory
    return Path(root_listing.strip())


def read_disabled_entries(config_path: Path) -> list[object]:
    config: object = json.loads(config_path.read_text(encoding=UTF8))
    entries: object = config.get(DISABLED_RULES_KEY, []) if isinstance(config, dict) else []
    if not isinstance(entries, list):
        raise ValueError(f"{CONFIG_RELATIVE_PATH}: {DISABLED_RULES_KEY} must be a list of rule IDs")
    return entries


def load_disabled_rule_ids(directory: Path) -> frozenset[str]:
    config_path: Path = find_repository_root(directory) / CONFIG_RELATIVE_PATH
    if not config_path.is_file():
        return frozenset()
    entries: list[object] = read_disabled_entries(config_path)
    unknown: list[str] = sorted(str(entry) for entry in entries if entry not in RULE_STATEMENTS)
    if unknown:
        raise ValueError(f"{CONFIG_RELATIVE_PATH}: {DISABLED_RULES_KEY} names unknown rules: {', '.join(unknown)}")
    return frozenset(str(entry) for entry in entries)


def mark_rule_disabled(result: RuleResult) -> RuleResult:
    return replace(result, verdict=Verdict.NOT_APPLICABLE, evidence=(DISABLED_EVIDENCE,))


def mark_disabled_rules(results: list[RuleResult], disabled_rule_ids: frozenset[str]) -> list[RuleResult]:
    return [mark_rule_disabled(result) if result.rule_id in disabled_rule_ids else result for result in results]
