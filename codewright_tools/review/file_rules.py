import re
from pathlib import PurePosixPath

from codewright_tools.review.changes import ChangedFile
from codewright_tools.review.findings import RuleResult, Verdict, summarize_rule
from codewright_tools.review.review_input import ReviewInput

SECTION = "General rules"
SECRET_FILE_NAME: re.Pattern[str] = re.compile(r"(^\.env|\.env$|credential|secret|\.pem$|\.key$|id_rsa)", re.IGNORECASE)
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
PLUGIN_COMPONENT_FOLDERS: frozenset[str] = frozenset({"agents", "commands", "output-styles", "skills"})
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


def is_artifact(path: str, artifact_paths: frozenset[PurePosixPath]) -> bool:
    file_path: PurePosixPath = PurePosixPath(path)
    return any(file_path.is_relative_to(artifact) for artifact in artifact_paths)


def is_documentation_outside_docs(path: str, artifact_paths: frozenset[PurePosixPath]) -> bool:
    folders: list[str] = path.split("/")[:-1]
    is_plugin_component: bool = bool(folders) and folders[0] in PLUGIN_COMPONENT_FOLDERS
    is_allowed_location: bool = DOCUMENTATION_FOLDER in folders or is_artifact(path, artifact_paths)
    return path.endswith(DOCUMENTATION_SUFFIX) and not is_allowed_location and not is_plugin_component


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
    offending: list[str] = [c.path for c in new_files if is_documentation_outside_docs(c.path, review.artifact_paths)]
    return summarize_rule("A8c", SECTION, Verdict.WARN, offending, len(new_files), "new files")


def report_size_budget(review: ReviewInput) -> RuleResult:
    return RuleResult("A9", "File size", Verdict.NOT_APPLICABLE, (SIZE_BUDGET_EVIDENCE,))
