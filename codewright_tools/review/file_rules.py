import re

from codewright_tools.review.changes import ChangedFile
from codewright_tools.review.findings import RuleResult, Verdict, summarize_rule
from codewright_tools.review.review_input import ReviewInput

SECTION = "General rules"
SECRET_FILE_NAME = re.compile(r"(^\.env|\.env$|credential|secret|\.pem$|\.key$|id_rsa)", re.IGNORECASE)
TEMPLATE_SUFFIXES: tuple[str, ...] = (".example", ".sample", ".template")
ROOT_FILES_ALLOWED: frozenset[str] = frozenset(
    {
        ".editorconfig",
        ".gitattributes",
        ".gitignore",
        ".gitlab-ci.yml",
        ".pre-commit-config.yaml",
        ".python-version",
        "CHANGELOG.md",
        "CLAUDE.md",
        "LICENSE",
        "Makefile",
        "README.md",
        "package.json",
        "pyproject.toml",
        "pyrightconfig.json",
        "requirements.txt",
        "setup.cfg",
        "tsconfig.json",
        "uv.lock",
    }
)
DOCUMENTATION_SUFFIX = ".md"
DOCUMENTATION_FOLDER = "docs"
SIZE_BUDGET_EVIDENCE = "judged by the reviewer, or by the project's own size-budget tests where it has them"


def list_new_files(review: ReviewInput) -> list[ChangedFile]:
    return [changed for changed in review.changed_files if changed.is_new]


def read_base_name(path: str) -> str:
    return path.rsplit("/", 1)[-1]


def is_secret_file(path: str) -> bool:
    name: str = read_base_name(path)
    return bool(SECRET_FILE_NAME.search(name)) and not name.endswith(TEMPLATE_SUFFIXES)


def is_root_file(path: str) -> bool:
    return "/" not in path and path not in ROOT_FILES_ALLOWED


def is_documentation_outside_docs(path: str) -> bool:
    return path.endswith(DOCUMENTATION_SUFFIX) and DOCUMENTATION_FOLDER not in path.split("/")[:-1]


def check_no_secret_files(review: ReviewInput) -> RuleResult:
    new_files: list[ChangedFile] = list_new_files(review)
    offending: list[str] = [c.path for c in new_files if is_secret_file(c.path)]
    return summarize_rule("A8a", SECTION, Verdict.FAIL, offending, len(new_files), "new files")


def check_no_new_root_files(review: ReviewInput) -> RuleResult:
    new_files: list[ChangedFile] = list_new_files(review)
    offending: list[str] = [c.path for c in new_files if is_root_file(c.path)]
    return summarize_rule("A8b", SECTION, Verdict.FAIL, offending, len(new_files), "new files")


def check_no_new_documentation(review: ReviewInput) -> RuleResult:
    new_files: list[ChangedFile] = list_new_files(review)
    offending: list[str] = [c.path for c in new_files if is_documentation_outside_docs(c.path)]
    return summarize_rule("A8c", SECTION, Verdict.WARN, offending, len(new_files), "new files")


def report_size_budget(review: ReviewInput) -> RuleResult:
    return RuleResult("A9", "File size", Verdict.NOT_APPLICABLE, (SIZE_BUDGET_EVIDENCE,))
