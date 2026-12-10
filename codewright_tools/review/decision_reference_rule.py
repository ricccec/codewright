from codewright_tools.review.changes import ChangedFile
from codewright_tools.review.decision_register import DECISION_ID_WORD
from codewright_tools.review.file_rules import is_artifact
from codewright_tools.review.findings import RuleResult, Verdict, summarize_rule
from codewright_tools.review.review_input import ReviewInput

SECTION = "Comments"


def list_decision_references(changed: ChangedFile, decision_ids: frozenset[str]) -> list[str]:
    references: list[str] = []
    for line_number, text in changed.added_lines.items():
        cited: list[str] = [word for word in DECISION_ID_WORD.findall(text) if word in decision_ids]
        references += [f"{changed.path}:{line_number} {decision_id}" for decision_id in cited]
    return references


def check_no_decision_ids_in_files(review: ReviewInput) -> RuleResult:
    if not review.decision_ids:
        return summarize_rule("A10", SECTION, Verdict.FAIL, [], 0, "decision register")
    checked: list[ChangedFile] = [c for c in review.changed_files if not is_artifact(c.path, review.artifact_paths)]
    references: list[str] = [item for changed in checked for item in list_decision_references(changed, review.decision_ids)]
    return summarize_rule("A10", SECTION, Verdict.FAIL, references, len(checked), "changed files")
