from dataclasses import dataclass, field
from pathlib import PurePosixPath

from codewright_tools.review.added_comments import AddedComment
from codewright_tools.review.changes import ChangedFile
from codewright_tools.review.commits import Commit


@dataclass(frozen=True)
class ReviewInput:
    commits: list[Commit]
    changed_files: list[ChangedFile]
    added_comments: list[AddedComment]
    artifact_paths: frozenset[PurePosixPath] = field(default_factory=frozenset)
    decision_ids: frozenset[str] = field(default_factory=frozenset)
