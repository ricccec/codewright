import ast
import re

from codewright_tools.review.added_comments import AddedComment
from codewright_tools.review.findings import RuleResult, Verdict, summarize_rule
from codewright_tools.review.python_source import is_source_path
from codewright_tools.review.review_input import ReviewInput

SECTION = "Comments"
CONSUMER_NAMING: re.Pattern[str] = re.compile(
    r"\b(used by|called by|called from|consumers?|callers?|added for|for the .{1,30} flow)\b", re.IGNORECASE
)
BUG_STORY: re.Pattern[str] = re.compile(
    r"\b(used to be|previously|formerly|was broken|before the fix|bugs?)\b", re.IGNORECASE
)
BLOCK_OPENER_SUFFIX = ":"
PLACEHOLDER_BODY = "\n    pass"


def parse_comment_as_code(comment_text: str) -> ast.Module | None:
    candidate: str = comment_text + PLACEHOLDER_BODY if comment_text.endswith(BLOCK_OPENER_SUFFIX) else comment_text
    try:
        return ast.parse(candidate)
    except (SyntaxError, ValueError):
        return None


def looks_like_code(comment_text: str) -> bool:
    tree: ast.Module | None = parse_comment_as_code(comment_text)
    if tree is None or not tree.body:
        return False
    statement: ast.stmt = tree.body[0]
    if isinstance(statement, ast.Expr):
        return isinstance(statement.value, ast.Call)
    return not (isinstance(statement, ast.AnnAssign) and statement.value is None)


def describe_comment(comment: AddedComment) -> str:
    return f"{comment.path}:{comment.line} '{comment.text}'"


def check_commented_out_code(review: ReviewInput) -> RuleResult:
    in_source: list[AddedComment] = [
        comment for comment in review.added_comments if comment.is_full_line and is_source_path(comment.path)
    ]
    offending: list[str] = [describe_comment(comment) for comment in in_source if looks_like_code(comment.text)]
    return summarize_rule("A2", SECTION, Verdict.WARN, offending, len(in_source), "added source comments")


def check_comments_matching(rule_id: str, review: ReviewInput, pattern: re.Pattern[str]) -> RuleResult:
    offending: list[str] = [describe_comment(c) for c in review.added_comments if pattern.search(c.text)]
    return summarize_rule(rule_id, SECTION, Verdict.WARN, offending, len(review.added_comments), "added comments")


def check_no_consumer_named(review: ReviewInput) -> RuleResult:
    return check_comments_matching("A4", review, CONSUMER_NAMING)


def check_no_bug_story(review: ReviewInput) -> RuleResult:
    return check_comments_matching("A5", review, BUG_STORY)
