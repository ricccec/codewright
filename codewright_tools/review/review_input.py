from dataclasses import dataclass

from codewright_tools.review.added_comments import AddedComment
from codewright_tools.review.changes import ChangedFile
from codewright_tools.review.commits import Commit


@dataclass(frozen=True)
class ReviewInput:
    commits: list[Commit]
    changed_files: list[ChangedFile]
    added_comments: list[AddedComment]
