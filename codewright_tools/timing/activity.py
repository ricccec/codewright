import json
import re
from enum import Enum
from pathlib import Path

CONFIG_FILE: Path = Path(".claude/codewright.json")
UTF8 = "utf-8"
ENVIRONMENT_PREFIX: re.Pattern[str] = re.compile(r"^(?:\w+=\S*\s+)+")
END_OF_COMMAND = r"(?=\s*(?:$|[;&|)}\n]|\d?>))"
MUTATION: re.Pattern[str] = re.compile(r"mutant|mutat", re.IGNORECASE)
REVIEW_COPY: re.Pattern[str] = re.compile(r"\bcodewright-review-copy\b")
TEST_COMMAND: re.Pattern[str] = re.compile(
    r"\b(?:pytest|unittest|vitest|jest|rspec|phpunit|ctest)\b"
    r"|\b(?:make|npm|pnpm|yarn|cargo|go|swift|dotnet|mvn|gradle|gradlew)\b[^;&|\n]*\btest"
    r"|\btest_\w+\.py\b|\b\w+-tests?\b"
)
CHECK_COMMAND: re.Pattern[str] = re.compile(
    r"\b(?:codewright-check|mypy|pyright|ruff|eslint|tsc|clippy|make|cmake|xcodebuild)\b|\b(?:cargo|swift|go|npm run) build\b"
)
WAIT: re.Pattern[str] = re.compile(r"\bsleep \d|\bpgrep\b")


class Activity(Enum):
    MODEL = "model"
    SUITES = "full suites"
    SOME_TESTS = "some tests"
    MUTATION = "mutation"
    CHECKS = "checks, builds"
    WAITING = "waiting"
    OTHER = "other"


def compile_suites_pattern(suites: str | list[str] | None) -> re.Pattern[str] | None:
    commands: list[str] = [suites] if isinstance(suites, str) else suites or []
    bare: list[str] = [ENVIRONMENT_PREFIX.sub("", command.strip()) for command in commands]
    alternatives: str = "|".join(re.escape(command) for command in bare if command)
    return re.compile(f"(?:{alternatives}){END_OF_COMMAND}") if alternatives else None


def load_suites_pattern(project: Path) -> re.Pattern[str] | None:
    config_path: Path = project / CONFIG_FILE
    if not config_path.is_file():
        return None
    config: dict = json.loads(config_path.read_text(encoding=UTF8))
    return compile_suites_pattern(config.get("suites"))


def is_wait(command: str) -> bool:
    return WAIT.search(command) is not None


def classify_command(command: str, suites: re.Pattern[str] | None) -> Activity:
    if MUTATION.search(command):
        return Activity.MUTATION
    if REVIEW_COPY.search(command) or (suites and suites.search(command)):
        return Activity.SUITES
    if TEST_COMMAND.search(command):
        return Activity.SOME_TESTS
    if CHECK_COMMAND.search(command):
        return Activity.CHECKS
    return Activity.WAITING if is_wait(command) else Activity.OTHER
