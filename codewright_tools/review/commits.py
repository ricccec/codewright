import re
from dataclasses import dataclass
from pathlib import Path

from codewright_tools.review.git_access import list_commit_shas, read_commit_message

SHORT_SHA_LENGTH = 8
GIT_COMMENT_PREFIX = "#"
PARAGRAPH_BREAK: re.Pattern[str] = re.compile(r"\n\s*\n")


@dataclass(frozen=True)
class Commit:
    sha: str
    subject: str
    body_paragraphs: tuple[str, ...]

    @property
    def short_sha(self) -> str:
        return self.sha[:SHORT_SHA_LENGTH]

    @property
    def message(self) -> str:
        return "\n\n".join([self.subject, *self.body_paragraphs])


def parse_commit_message(sha: str, message: str) -> Commit:
    subject, _, rest = message.strip().partition("\n")
    paragraphs: list[str] = [part.strip() for part in PARAGRAPH_BREAK.split(rest.strip())]
    return Commit(sha, subject.strip(), tuple(part for part in paragraphs if part))


def strip_git_comment_lines(message: str) -> str:
    kept_lines: list[str] = [line for line in message.splitlines() if not line.startswith(GIT_COMMENT_PREFIX)]
    return "\n".join(kept_lines)


def load_commits(range_spec: str, repo: Path) -> list[Commit]:
    shas: list[str] = list_commit_shas(range_spec, repo)
    return [parse_commit_message(sha, read_commit_message(sha, repo)) for sha in shas]
