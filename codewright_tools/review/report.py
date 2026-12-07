from codewright_tools.review.findings import VERDICT_LABELS, RuleResult, Verdict
from codewright_tools.review.rule_statements import RULE_STATEMENTS

TABLE_HEADER = "| rule | conventions section | verdict | evidence |\n|---|---|---|---|"
MAX_EVIDENCE_ITEMS = 12
EVIDENCE_SEPARATOR = "; "
FAILING_EXIT_CODE = 1


def escape_cell(text: str) -> str:
    return text.replace("|", "\\|").replace("\n", " ")


def format_evidence(evidence: tuple[str, ...]) -> str:
    shown: list[str] = [escape_cell(item) for item in evidence[:MAX_EVIDENCE_ITEMS]]
    hidden: int = len(evidence) - len(shown)
    if hidden > 0:
        shown.append(f"+{hidden} more")
    return EVIDENCE_SEPARATOR.join(shown)


def format_rule(rule_id: str) -> str:
    statement: str | None = RULE_STATEMENTS.get(rule_id)
    return rule_id if statement is None else f"{rule_id} {statement}"


def format_row(result: RuleResult) -> str:
    label: str = VERDICT_LABELS[result.verdict]
    return f"| {format_rule(result.rule_id)} | {result.section} | {label} | {format_evidence(result.evidence)} |"


def render_table(results: list[RuleResult]) -> str:
    rows: list[str] = [format_row(result) for result in results]
    return "\n".join([TABLE_HEADER, *rows])


def keep_findings(results: list[RuleResult]) -> list[RuleResult]:
    return [result for result in results if result.verdict in (Verdict.FAIL, Verdict.WARN)]


def compute_exit_code(results: list[RuleResult]) -> int:
    return FAILING_EXIT_CODE if any(result.verdict == Verdict.FAIL for result in results) else 0
